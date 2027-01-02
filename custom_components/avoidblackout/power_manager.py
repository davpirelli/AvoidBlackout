"""PowerManager - logica di load shedding e ripristino automatico."""
from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timedelta
from functools import partial
import logging
from typing import Any, Callable

from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.event import (
    async_call_later,
    async_track_state_change_event,
    async_track_time_interval,
)
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    ACTION_SHED,
    ACTION_SHED_FAILED,
    CONF_DEBOUNCE_TIME,
    CONF_MANAGED_ENTITIES,
    CONF_MANUAL_RESTORE_ONLY,
    CONF_MAX_THRESHOLD,
    CONF_MIN_OFF_TIME,
    CONF_RESTORE_DELAY,
    CONF_RESTORE_MARGIN,
    CONF_RESTORE_MAX_ATTEMPTS,
    CONF_RESTORE_MODE,
    CONF_RESTORE_STABLE_TIME,
    CONF_TEST_MODE,
    DEFAULT_DEBOUNCE,
    DEFAULT_MIN_OFF_TIME,
    DEFAULT_RESTORE_DELAY,
    DEFAULT_RESTORE_MARGIN,
    DEFAULT_RESTORE_MAX_ATTEMPTS,
    DEFAULT_RESTORE_MODE_LEGACY,
    DEFAULT_RESTORE_STABLE_TIME,
    DEFAULT_UNKNOWN_LOAD_POWER,
    DEVICE_IDLE_POWER_THRESHOLD,
    EVENT_LOAD_SHEDDING,
    EVENT_TYPE_LOAD_RESTORED,
    EVENT_TYPE_LOAD_SHED,
    EVENT_TYPE_OVERLOAD_ENDED,
    EVENT_TYPE_OVERLOAD_STARTED,
    EVENT_TYPE_RESTORE_BLOCKED,
    EVENT_TYPE_TO_BUS,
    FLAP_WINDOW,
    POWER_DROP_MEASURE_DELAY,
    RESTORE_BACKOFF_BASE,
    RESTORE_MIN_GAP,
    RESTORE_MODE_OFF,
    RESTORE_MODE_SMART,
    RESTORE_MODE_TIMED,
    RESTORE_TICK_INTERVAL,
    SIGNAL_EVENT,
    STATE_MONITORING,
    STATE_SHEDDING,
    STATE_WAITING,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .coordinator import PowerCoordinator
from .notifier import Notifier
from .overload_log import OverloadLog
from .power_sensors import find_power_sensor, state_to_watts

_LOGGER = logging.getLogger(__name__)


@dataclass
class ShedLoad:
    """Un carico sganciato dall'integrazione, in attesa di ripristino."""

    entity_id: str
    name: str
    priority: int
    shed_at: datetime
    power: float | None  # consumo stimato in W (None = misura in corso)
    power_source: str  # "sensor" | "drop" | "default"
    attempts: int = 0  # ripristini automatici falliti (ri-sganciato subito dopo)
    blocked: bool = False  # ripristino automatico sospeso
    not_before: datetime | None = None  # backoff dopo tentativi falliti

    @property
    def estimated_power(self) -> float:
        return self.power if self.power is not None else float(DEFAULT_UNKNOWN_LOAD_POWER)

    def as_dict(self) -> dict[str, Any]:
        return {
            "entity_id": self.entity_id,
            "name": self.name,
            "priority": self.priority,
            "shed_at": self.shed_at.isoformat(),
            "power": self.power,
            "power_source": self.power_source,
            "attempts": self.attempts,
            "blocked": self.blocked,
            "not_before": self.not_before.isoformat() if self.not_before else None,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ShedLoad:
        not_before = data.get("not_before")
        return cls(
            entity_id=data["entity_id"],
            name=data.get("name", data["entity_id"]),
            priority=int(data.get("priority", 0)),
            shed_at=dt_util.parse_datetime(data["shed_at"]) or dt_util.utcnow(),
            power=data.get("power"),
            power_source=data.get("power_source", "default"),
            attempts=int(data.get("attempts", 0)),
            blocked=bool(data.get("blocked", False)),
            not_before=dt_util.parse_datetime(not_before) if not_before else None,
        )


class PowerManager:
    """Gestisce load shedding e ripristino con una macchina a stati.

    Sgancio:
        MONITORING → (sopra soglia) → WAITING → (ancora sopra dopo debounce)
        → SHEDDING (spegne il prossimo carico) → WAITING → ...
        In qualsiasi momento, se il consumo rientra: → MONITORING.

    Ripristino (valutato ogni RESTORE_TICK_INTERVAL secondi, solo in MONITORING):
        - ordine LIFO: l'ultimo carico sganciato è il primo riacceso
        - rispetta il tempo minimo di spegnimento e il backoff anti-flapping
        - modalità "timed": dopo X minuti, se il consumo è sotto soglia
        - modalità "smart": quando consumo + potenza stimata + margine <= soglia
          per almeno `restore_stable_time` secondi
    """

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: PowerCoordinator,
        notifier: Notifier,
        log: OverloadLog,
        entry_id: str,
        device_id: str | None,
        config: dict[str, Any],
    ) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self.notifier = notifier
        self.log = log
        self.entry_id = entry_id
        self.device_id = device_id

        self._managed_entities: list[str] = list(config[CONF_MANAGED_ENTITIES])
        self._test_mode: bool = config.get(CONF_TEST_MODE, False)
        self.apply_config(config, notify=False)

        self._state = STATE_MONITORING
        self._overload_active = False
        self._debounce_unsub: CALLBACK_TYPE | None = None
        self._current_priority_index = 0

        self._shed: list[ShedLoad] = []
        self._recently_restored: dict[str, tuple[datetime, int]] = {}
        self._last_restore_at: datetime | None = None
        self._restoring = False
        self._headroom_since: datetime | None = None
        self._headroom_entity: str | None = None
        self._last_restore_status: dict[str, Any] = {}

        self._own_context_ids: deque[str] = deque(maxlen=50)
        self._listeners: set[Callable[[], None]] = set()
        self._unsubs: list[CALLBACK_TYPE] = []
        self._pending_timers: set[CALLBACK_TYPE] = set()
        self._store: Store = Store(hass, STORAGE_VERSION, STORAGE_KEY.format(entry_id))

        # Mapping switch_entity_id -> power_sensor_entity_id (auto-discovered).
        self._device_power_sensors: dict[str, str] = {}

    # ─── Configurazione ──────────────────────────────────────────────────────

    @callback
    def apply_config(self, config: dict[str, Any], notify: bool = True) -> None:
        """Applica a caldo i parametri che non richiedono un reload."""
        self._threshold = int(config[CONF_MAX_THRESHOLD])
        # Solo riordino: l'aggiunta o rimozione di dispositivi passa da un reload
        if set(config[CONF_MANAGED_ENTITIES]) == set(self._managed_entities):
            self._managed_entities = list(config[CONF_MANAGED_ENTITIES])
        self._debounce_time = int(config.get(CONF_DEBOUNCE_TIME, DEFAULT_DEBOUNCE))
        new_mode = config.get(CONF_RESTORE_MODE, DEFAULT_RESTORE_MODE_LEGACY)
        if getattr(self, "_restore_mode", new_mode) != new_mode:
            self._headroom_since = None
            self._headroom_entity = None
        self._restore_mode = new_mode
        self._restore_delay = int(config.get(CONF_RESTORE_DELAY, DEFAULT_RESTORE_DELAY))
        self._min_off_time = int(config.get(CONF_MIN_OFF_TIME, DEFAULT_MIN_OFF_TIME))
        self._restore_margin = int(config.get(CONF_RESTORE_MARGIN, DEFAULT_RESTORE_MARGIN))
        self._restore_stable_time = int(
            config.get(CONF_RESTORE_STABLE_TIME, DEFAULT_RESTORE_STABLE_TIME)
        )
        self._max_attempts = int(
            config.get(CONF_RESTORE_MAX_ATTEMPTS, DEFAULT_RESTORE_MAX_ATTEMPTS)
        )
        self._manual_only: set[str] = set(config.get(CONF_MANUAL_RESTORE_ONLY) or [])
        if notify:
            self._notify_listeners()

    @property
    def state(self) -> str:
        return self._state

    @property
    def restore_mode(self) -> str:
        return self._restore_mode

    @property
    def shed_loads(self) -> list[ShedLoad]:
        return list(self._shed)

    # ─── Listener interni (entità) ───────────────────────────────────────────

    @callback
    def async_add_listener(self, update_callback: Callable[[], None]) -> CALLBACK_TYPE:
        """Aggiunge un listener per i cambiamenti di stato del manager."""
        self._listeners.add(update_callback)

        @callback
        def remove_listener() -> None:
            self._listeners.discard(update_callback)

        return remove_listener

    @callback
    def _notify_listeners(self) -> None:
        for update_callback in list(self._listeners):
            update_callback()

    # ─── Avvio / arresto ─────────────────────────────────────────────────────

    async def async_start(self) -> None:
        """Avvia il PowerManager."""
        self._discover_device_power_sensors()
        await self._async_load_storage()

        self._unsubs.append(self.coordinator.async_add_listener(self._handle_power_update))
        self._unsubs.append(self.log.async_add_listener(self._notify_listeners))
        self._unsubs.append(
            async_track_state_change_event(
                self.hass, self._managed_entities, self._handle_entity_state_change
            )
        )
        self._unsubs.append(
            async_track_time_interval(
                self.hass, self._async_tick, timedelta(seconds=RESTORE_TICK_INTERVAL)
            )
        )
        _LOGGER.info(
            "PowerManager avviato (ripristino=%s, carichi sganciati in memoria=%d)",
            self._restore_mode,
            len(self._shed),
        )

        if self.coordinator.data:
            self._call_later(1, lambda _now: self._handle_power_update())

    async def async_stop(self) -> None:
        """Ferma il PowerManager. Lo storico dei carichi sganciati resta su disco."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        for unsub in list(self._pending_timers):
            unsub()
        self._pending_timers.clear()
        self._cancel_debounce()
        await self._store.async_save(self._storage_data())
        self._state = STATE_MONITORING
        _LOGGER.info("PowerManager fermato")

    @callback
    def _call_later(self, delay: float, action: Callable[[datetime], None]) -> None:
        """async_call_later tracciato, cancellato automaticamente allo stop."""
        unsub: CALLBACK_TYPE | None = None

        @callback
        def _run(now: datetime) -> None:
            self._pending_timers.discard(unsub)
            action(now)

        unsub = async_call_later(self.hass, delay, _run)
        self._pending_timers.add(unsub)

    # ─── Persistenza ─────────────────────────────────────────────────────────

    def _storage_data(self) -> dict[str, Any]:
        return {"shed": [load.as_dict() for load in self._shed]}

    @callback
    def _save(self) -> None:
        self._store.async_delay_save(self._storage_data, 1)

    async def _async_load_storage(self) -> None:
        data = await self._store.async_load() or {}
        loads = []
        for raw in data.get("shed", []):
            try:
                load = ShedLoad.from_dict(raw)
            except (KeyError, TypeError, ValueError) as err:
                _LOGGER.warning("Record carico sganciato non valido %s: %s", raw, err)
                continue
            if load.entity_id not in self._managed_entities:
                _LOGGER.info("%s non è più gestito, rimosso dallo storico", load.entity_id)
                continue
            state = self.hass.states.get(load.entity_id)
            if state is not None and state.state == "on":
                _LOGGER.info("%s è già acceso, rimosso dallo storico", load.entity_id)
                continue
            loads.append(load)
        self._shed = loads

    # ─── Macchina a stati: sgancio ───────────────────────────────────────────

    @callback
    def _handle_power_update(self) -> None:
        """Chiamato quando il coordinator aggiorna i dati di potenza."""
        data = self.coordinator.data
        if not data or not data.get("available", True):
            return

        is_over = data.get("is_over_threshold", False)

        if is_over:
            if not self._overload_active:
                self._overload_active = True
                self._reset_headroom()
                _LOGGER.info(
                    "Soglia superata (%.1fW > %dW)", data["total_power"], self._threshold
                )
                self.log.overload_started(self._threshold)
                self._fire(EVENT_TYPE_OVERLOAD_STARTED, {})
            if self._state == STATE_MONITORING:
                self._start_debounce()
        elif self._state == STATE_WAITING:
            _LOGGER.info("Consumo rientrato sotto soglia durante l'attesa")
            self._to_monitoring()
        elif self._state == STATE_MONITORING:
            self._end_overload_if_needed()

    @callback
    def _handle_entity_state_change(self, event: Event) -> None:
        """Un dispositivo gestito ha cambiato stato."""
        entity_id = event.data.get("entity_id")
        new_state = event.data.get("new_state")
        if new_state is None or new_state.state != "on":
            return

        load = self._find_shed(entity_id)
        if load is not None and not self._is_own_context(event.context):
            # Riacceso da qualcun altro: l'utente ha ripreso il controllo
            _LOGGER.info("%s riacceso dall'esterno, rimosso dai carichi sganciati", entity_id)
            self._shed.remove(load)
            self._save()
            self._notify_listeners()
            self._fire(
                EVENT_TYPE_LOAD_RESTORED,
                self._load_event_data(load) | {"source": "external"},
            )

        # Acceso durante un sovraccarico: il consumo potrebbe non cambiare subito,
        # quindi forziamo una valutazione.
        if self._state == STATE_MONITORING:
            data = self.coordinator.data
            if data and data.get("is_over_threshold"):
                _LOGGER.info("%s acceso durante un sovraccarico, rivaluto", entity_id)
                self._handle_power_update()

    @callback
    def _start_debounce(self) -> None:
        self._cancel_debounce()
        self._state = STATE_WAITING
        self._debounce_unsub = async_call_later(
            self.hass, self._debounce_time, self._on_debounce_expired
        )
        self._notify_listeners()

    @callback
    def _cancel_debounce(self) -> None:
        if self._debounce_unsub:
            self._debounce_unsub()
            self._debounce_unsub = None

    @callback
    def _on_debounce_expired(self, _now: datetime) -> None:
        self._debounce_unsub = None
        data = self.coordinator.data or {}
        if data.get("is_over_threshold"):
            _LOGGER.warning(
                "Soglia ancora superata dopo %ds (%.1fW > %dW), sgancio un carico",
                self._debounce_time,
                data.get("total_power", 0),
                self._threshold,
            )
            self._state = STATE_SHEDDING
            self._notify_listeners()
            self.hass.async_create_task(self._async_shed_next_load())
        else:
            self._to_monitoring()

    @callback
    def _to_monitoring(self) -> None:
        self._cancel_debounce()
        changed = self._state != STATE_MONITORING
        self._state = STATE_MONITORING
        self._current_priority_index = 0
        self._end_overload_if_needed()
        if changed:
            self._notify_listeners()

    @callback
    def _end_overload_if_needed(self) -> None:
        data = self.coordinator.data or {}
        if self._overload_active and not data.get("is_over_threshold"):
            self._overload_active = False
            _LOGGER.info("Sovraccarico terminato (%.1fW)", data.get("total_power", 0))
            cause = self._cause_event_data()
            self.log.overload_ended()
            self._fire(EVENT_TYPE_OVERLOAD_ENDED, cause)

    def _select_target(self) -> tuple[int, str, float | None] | None:
        """Primo carico in ordine di priorità acceso, non già sganciato e in uso."""
        shed_ids = {load.entity_id for load in self._shed}
        for index, entity_id in enumerate(self._managed_entities):
            if entity_id in shed_ids:
                continue
            state = self.hass.states.get(entity_id)
            if not state or state.state != "on":
                continue
            power = self._get_device_power(entity_id)
            if power is not None and power < DEVICE_IDLE_POWER_THRESHOLD:
                _LOGGER.info(
                    "%s (priorità %d) acceso ma inattivo (%.1fW), salto", entity_id, index, power
                )
                continue
            return index, entity_id, power
        return None

    async def _async_shed_next_load(self) -> None:
        """Spegne il prossimo carico disponibile in ordine di priorità."""
        target = self._select_target()
        data = self.coordinator.data or {}
        total_power = data.get("total_power", 0)

        if target is None:
            _LOGGER.warning(
                "Nessun carico da sganciare: tutti spenti, inattivi o già sganciati "
                "(consumo %.1fW > %dW)",
                total_power,
                self._threshold,
            )
            self.log.no_load_available()
            self._to_monitoring()
            return

        index, entity_id, power = target
        self._current_priority_index = index
        name = self._friendly_name(entity_id)
        # Letta prima dello spegnimento, che può già far rientrare il consumo
        cause = self.log.current_cause
        cause_data = self._cause_event_data()

        if self._test_mode:
            _LOGGER.info("TEST MODE: simulo lo sgancio di %s (priorità %d)", entity_id, index)
        else:
            _LOGGER.warning("Sgancio %s (priorità %d)", entity_id, index)
            try:
                await self._async_switch(entity_id, "turn_off")
            except Exception as err:  # noqa: BLE001
                _LOGGER.error("Errore durante lo spegnimento di %s: %s", entity_id, err)
                self.log.add_action(ACTION_SHED_FAILED, entity_id, name, power, str(err))
                self._fire_legacy_event(entity_id, total_power, error=str(err))
                self._after_shed()
                return

        now = dt_util.utcnow()
        attempts = 0
        previous = self._recently_restored.pop(entity_id, None)
        if previous and (now - previous[0]).total_seconds() <= FLAP_WINDOW:
            attempts = previous[1] + 1
            _LOGGER.warning(
                "%s ri-sganciato %ds dopo il ripristino (tentativo fallito n.%d)",
                entity_id,
                (now - previous[0]).total_seconds(),
                attempts,
            )

        load = ShedLoad(
            entity_id=entity_id,
            name=name,
            priority=index,
            shed_at=now,
            power=power,
            power_source="sensor" if power is not None else "default",
            attempts=attempts,
        )
        if attempts:
            backoff = RESTORE_BACKOFF_BASE * 2 ** (attempts - 1)
            load.not_before = now + timedelta(seconds=self._min_off_time + backoff)
            load.blocked = attempts >= self._max_attempts

        self._shed.append(load)
        self._save()
        self.log.add_action(ACTION_SHED, entity_id, name, power)
        if power is None:
            self._call_later(
                POWER_DROP_MEASURE_DELAY,
                partial(self._measure_power_drop, entity_id, total_power),
            )

        self._fire(
            EVENT_TYPE_LOAD_SHED,
            self._load_event_data(load) | {"total_before": total_power} | cause_data,
        )
        self._fire_legacy_event(entity_id, total_power)
        self.hass.async_create_task(
            self.notifier.async_load_shed(
                name,
                power,
                total_power,
                self._threshold,
                self._shed_names(),
                self._test_mode,
                manual_only=self.is_manual_only(entity_id),
                cause=cause,
            )
        )
        if load.blocked:
            self._fire(EVENT_TYPE_RESTORE_BLOCKED, self._load_event_data(load))
            self.hass.async_create_task(self.notifier.async_restore_blocked(name, attempts))

        self._after_shed()

    @callback
    def _after_shed(self) -> None:
        """Dopo uno sgancio: se il consumo è già rientrato torna subito in monitoring
        (l'aggiornamento di potenza può arrivare mentre eravamo in SHEDDING),
        altrimenti attende un altro debounce prima di sganciare ancora."""
        if (self.coordinator.data or {}).get("is_over_threshold"):
            self._start_debounce()
        else:
            self._to_monitoring()

    @callback
    def _measure_power_drop(self, entity_id: str, total_before: float, _now: datetime) -> None:
        """Stima la potenza di un carico senza sensore dal calo del consumo totale."""
        load = self._find_shed(entity_id)
        if load is None or load.power is not None:
            return
        total_now = (self.coordinator.data or {}).get("total_power", total_before)
        drop = total_before - total_now
        if drop >= DEVICE_IDLE_POWER_THRESHOLD:
            load.power, load.power_source = round(drop, 1), "drop"
        else:
            load.power, load.power_source = float(DEFAULT_UNKNOWN_LOAD_POWER), "default"
        _LOGGER.info(
            "Potenza stimata di %s: %.0fW (%s)", entity_id, load.power, load.power_source
        )
        self._save()
        self._notify_listeners()

    # ─── Ripristino ──────────────────────────────────────────────────────────

    def is_manual_only(self, entity_id: str) -> bool:
        """True se il carico va riacceso solo a mano (mai automaticamente)."""
        return entity_id in self._manual_only

    def _next_restore_candidate(self) -> ShedLoad | None:
        """LIFO: l'ultimo sganciato non bloccato e non "solo manuale"."""
        return next(
            (
                load
                for load in reversed(self._shed)
                if not load.blocked and not self.is_manual_only(load.entity_id)
            ),
            None,
        )

    def _earliest_restore(self, load: ShedLoad) -> datetime:
        """Primo istante in cui il carico può essere ripristinato (vincoli di tempo)."""
        earliest = load.shed_at + timedelta(seconds=self._min_off_time)
        if load.not_before and load.not_before > earliest:
            earliest = load.not_before
        if self._restore_mode == RESTORE_MODE_TIMED:
            timed = load.shed_at + timedelta(minutes=self._restore_delay)
            earliest = max(earliest, timed)
        if self._last_restore_at:
            gap = self._last_restore_at + timedelta(
                seconds=max(RESTORE_MIN_GAP, self._debounce_time)
            )
            earliest = max(earliest, gap)
        return earliest

    @callback
    def _reset_headroom(self) -> None:
        if self._headroom_since is not None:
            self._headroom_since = None
            self._headroom_entity = None
            self._notify_listeners()

    @callback
    def _async_tick(self, _now: datetime) -> None:
        self.evaluate_restore()
        # Lo stato del ripristino dipende anche dal tempo (es. finito il tempo
        # minimo di spegnimento si passa ad "attesa margine"): aggiorna le entità
        # solo quando cambia davvero.
        status = self.restore_status()
        if status != self._last_restore_status:
            self._last_restore_status = status
            self._notify_listeners()

    @callback
    def evaluate_restore(self) -> None:
        """Valuta se riaccendere il prossimo carico sganciato."""
        data = self.coordinator.data or {}
        if (
            self._restore_mode == RESTORE_MODE_OFF
            or self._state != STATE_MONITORING
            or self._overload_active
            or self._restoring
            or not data.get("available", True)
        ):
            self._reset_headroom()
            return

        load = self._next_restore_candidate()
        if load is None:
            self._reset_headroom()
            return

        now = dt_util.utcnow()
        if now < self._earliest_restore(load):
            self._reset_headroom()
            return

        total = data.get("total_power", 0)
        ready = False

        if self._restore_mode == RESTORE_MODE_TIMED:
            ready = total < self._threshold
        elif self._restore_mode == RESTORE_MODE_SMART:
            needed = load.estimated_power + self._restore_margin
            if total + needed <= self._threshold:
                if self._headroom_entity != load.entity_id or self._headroom_since is None:
                    self._headroom_since = now
                    self._headroom_entity = load.entity_id
                    _LOGGER.debug(
                        "Margine sufficiente per %s (%.0fW + %.0fW <= %dW), attendo %ds",
                        load.entity_id,
                        total,
                        needed,
                        self._threshold,
                        self._restore_stable_time,
                    )
                    self._notify_listeners()
                ready = (now - self._headroom_since).total_seconds() >= self._restore_stable_time
            else:
                self._reset_headroom()

        if ready:
            self._restoring = True
            self.hass.async_create_task(self._async_restore(load, automatic=True))

    async def _async_restore(self, load: ShedLoad, automatic: bool) -> bool:
        """Riaccende un carico sganciato."""
        self._restoring = True
        try:
            if self._test_mode:
                _LOGGER.info("TEST MODE: simulo il ripristino di %s", load.entity_id)
            else:
                _LOGGER.info(
                    "Ripristino %s di %s", "automatico" if automatic else "manuale", load.entity_id
                )
                try:
                    await self._async_switch(load.entity_id, "turn_on")
                except Exception as err:  # noqa: BLE001
                    _LOGGER.error("Errore durante il ripristino di %s: %s", load.entity_id, err)
                    load.not_before = dt_util.utcnow() + timedelta(seconds=60)
                    self._reset_headroom()
                    return False
        finally:
            self._restoring = False

        now = dt_util.utcnow()
        if load in self._shed:
            self._shed.remove(load)
        if automatic:
            self._recently_restored[load.entity_id] = (now, load.attempts)
        self._last_restore_at = now
        self._headroom_since = None
        self._headroom_entity = None
        self._save()
        self._notify_listeners()

        total = (self.coordinator.data or {}).get("total_power", 0)
        self._fire(
            EVENT_TYPE_LOAD_RESTORED,
            self._load_event_data(load) | {"source": "automatic" if automatic else "manual"},
        )
        self.hass.async_create_task(
            self.notifier.async_load_restored(
                load.name, total, self._threshold, self._shed_names(), automatic, self._test_mode
            )
        )
        return True

    async def async_restore_loads(self, entity_ids: list[str] | None = None) -> int:
        """Ripristino manuale (servizio / card). Ignora margine e tempi di attesa."""
        targets = [
            load
            for load in reversed(self._shed)
            if not entity_ids or load.entity_id in entity_ids
        ]
        restored = 0
        for load in targets:
            if await self._async_restore(load, automatic=False):
                restored += 1
        # Un ripristino manuale "perdona" i tentativi falliti
        for entity_id in entity_ids or list(self._recently_restored):
            self._recently_restored.pop(entity_id, None)
        return restored

    @callback
    def reset_shutdown_history(self) -> None:
        """Dimentica i carichi sganciati senza riaccenderli."""
        old_count = len(self._shed)
        self._shed = []
        self._recently_restored.clear()
        self._current_priority_index = 0
        self._reset_headroom()
        self._save()
        self._notify_listeners()
        _LOGGER.info("Storico sganci azzerato (%d carichi dimenticati)", old_count)

    async def simulate_overload(self) -> None:
        """Simula uno sgancio (solo in modalità test)."""
        if not self._test_mode:
            _LOGGER.warning("simulate_overload ignorato: la modalità test non è attiva")
            return
        _LOGGER.info("SIMULAZIONE: forzo uno sgancio")
        self._state = STATE_SHEDDING
        self._notify_listeners()
        await self._async_shed_next_load()

    # ─── Helpers ─────────────────────────────────────────────────────────────

    async def _async_switch(self, entity_id: str, service: str) -> None:
        """Accende/spegne un'entità con un context nostro (per riconoscere i nostri cambi)."""
        if self.hass.states.get(entity_id) is None:
            raise ValueError(f"Entità {entity_id} non esiste")
        context = Context()
        self._own_context_ids.append(context.id)
        await self.hass.services.async_call(
            entity_id.split(".")[0],
            service,
            {"entity_id": entity_id},
            blocking=True,
            context=context,
        )

    def _is_own_context(self, context: Context | None) -> bool:
        if context is None:
            return False
        return context.id in self._own_context_ids or (
            context.parent_id is not None and context.parent_id in self._own_context_ids
        )

    def _find_shed(self, entity_id: str) -> ShedLoad | None:
        return next((load for load in self._shed if load.entity_id == entity_id), None)

    def _friendly_name(self, entity_id: str) -> str:
        state = self.hass.states.get(entity_id)
        return state.name if state else entity_id

    def _shed_names(self) -> list[str]:
        return [load.name for load in self._shed]

    def _cause_event_data(self) -> dict[str, Any]:
        """Causa probabile del sovraccarico in corso, per gli eventi."""
        cause = self.log.current_cause or {}
        return {
            "cause": cause.get("name"),
            "cause_entity_id": cause.get("entity_id"),
            "cause_power": cause.get("rise"),
        }

    def _load_event_data(self, load: ShedLoad) -> dict[str, Any]:
        return {
            "entity_id": load.entity_id,
            "name": load.name,
            "power": load.power,
            "priority": load.priority,
            "attempts": load.attempts,
            "manual_only": self.is_manual_only(load.entity_id),
        }

    @callback
    def _fire(self, event_type: str, data: dict[str, Any]) -> None:
        """Genera un evento sul bus e lo inoltra alle entità (event/device trigger)."""
        status = self.coordinator.data or {}
        payload = {
            "entry_id": self.entry_id,
            "device_id": self.device_id,
            "type": event_type,
            **data,
            "total_power": status.get("total_power", 0),
            "threshold": self._threshold,
            "shed_loads": self._shed_names(),
            "shed_entities": [load.entity_id for load in self._shed],
            "test_mode": self._test_mode,
            "timestamp": dt_util.utcnow().isoformat(),
        }
        self.hass.bus.async_fire(EVENT_TYPE_TO_BUS[event_type], payload)
        async_dispatcher_send(self.hass, SIGNAL_EVENT.format(self.entry_id), event_type, payload)

    @callback
    def _fire_legacy_event(
        self, entity_id: str, total_power: float, error: str | None = None
    ) -> None:
        """Evento `powermanager_load_shedding` (compatibilità con versioni <= 1.2)."""
        event_data = {
            "entity_id": entity_id,
            "name": self._friendly_name(entity_id),
            "priority": self._current_priority_index,
            "total_power": total_power,
            "threshold": self._threshold,
            "shed_loads": self._shed_names(),
            "timestamp": dt_util.now().isoformat(),
            "test_mode": self._test_mode,
        }
        if error:
            event_data["error"] = error
        self.hass.bus.async_fire(EVENT_LOAD_SHEDDING, event_data)

    def _discover_device_power_sensors(self) -> None:
        """Per ogni carico gestito cerca un sensore di potenza nello stesso device."""
        self._device_power_sensors = {}

        for switch_entity_id in self._managed_entities:
            power_sensor_id = find_power_sensor(self.hass, switch_entity_id)
            if power_sensor_id:
                self._device_power_sensors[switch_entity_id] = power_sensor_id
                _LOGGER.info("Discovery: %s -> sensore potenza %s", switch_entity_id, power_sensor_id)
            else:
                _LOGGER.info(
                    "Nessun sensore di potenza per %s: la potenza sarà stimata "
                    "dal calo del consumo totale",
                    switch_entity_id,
                )

    def _get_device_power(self, switch_entity_id: str) -> float | None:
        sensor_id = self._device_power_sensors.get(switch_entity_id)
        if sensor_id is None:
            return None
        return state_to_watts(self.hass.states.get(sensor_id))

    # ─── Stato per sensori e card ────────────────────────────────────────────

    def restore_status(self) -> dict[str, Any]:
        """Informazioni sul prossimo ripristino, per la card e le automazioni."""
        status: dict[str, Any] = {"mode": self._restore_mode}
        manual = [load.name for load in self._shed if self.is_manual_only(load.entity_id)]
        if manual:
            status["manual_only"] = manual
        load = self._next_restore_candidate()
        if self._restore_mode == RESTORE_MODE_OFF or load is None:
            return status

        status["next_entity"] = load.entity_id
        status["next_name"] = load.name
        earliest = self._earliest_restore(load)
        now = dt_util.utcnow()

        if self._restore_mode == RESTORE_MODE_SMART:
            status["needed_power"] = round(load.estimated_power + self._restore_margin)
            if earliest > now:
                status["eta"] = earliest.isoformat()
            elif self._headroom_since is not None and self._headroom_entity == load.entity_id:
                status["eta"] = (
                    self._headroom_since + timedelta(seconds=self._restore_stable_time)
                ).isoformat()
            else:
                status["waiting_for_headroom"] = True
        else:
            status["eta"] = earliest.isoformat()
        return status

    def load_info(self, load: ShedLoad) -> dict[str, Any]:
        """Dati di un carico sganciato per sensori e card."""
        return load.as_dict() | {"manual_only": self.is_manual_only(load.entity_id)}

    def get_status(self) -> dict[str, Any]:
        """Stato corrente del PowerManager."""
        return {
            "state": self._state,
            "shutdown_entities": [load.entity_id for load in self._shed],
            "shed_loads": [self.load_info(load) for load in self._shed],
            "next_priority_index": self._current_priority_index,
            "test_mode": self._test_mode,
            "threshold": self._threshold,
            "debounce_time": self._debounce_time,
            "managed_entities_count": len(self._managed_entities),
            "restore": self.restore_status(),
        }
