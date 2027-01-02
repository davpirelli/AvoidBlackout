"""Registro dei sovraccarichi: cosa era acceso, cosa li ha causati, cosa è stato spento.

Ogni superamento della soglia diventa un "episodio" salvato su disco. Il file viene
scritto subito all'inizio del sovraccarico: se scatta il contatore e Home Assistant
si spegne di colpo, al riavvio l'episodio risulta ancora aperto e viene segnalato
come possibile blackout.
"""
from __future__ import annotations

from collections import deque
from collections.abc import Callable
from datetime import datetime
import logging
from typing import Any
from uuid import uuid4

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .const import (
    CONF_MANAGED_ENTITIES,
    CONF_OBSERVED_ENTITIES,
    CONF_POWER_SENSORS,
    CONF_TEST_MODE,
    DEVICE_IDLE_POWER_THRESHOLD,
    LOG_ANALYSIS_TIME,
    LOG_BUFFER_TIME,
    LOG_CAUSE_WINDOW,
    LOG_MAX_CHARTS,
    LOG_MAX_EPISODES,
    LOG_MAX_SAMPLES,
    LOG_MERGE_WINDOW,
    LOG_MIN_RISE,
    LOG_SAVE_INTERVAL,
    LOG_STORAGE_KEY,
    LOG_TAIL_TIME,
    OFF_STATES,
    OUTCOME_INTERRUPTED,
    OUTCOME_OPEN,
    OUTCOME_RESOLVED,
    OUTCOME_STOPPED,
    STORAGE_VERSION,
)
from .coordinator import PowerCoordinator
from .power_sensors import find_power_sensor, state_to_watts

_LOGGER = logging.getLogger(__name__)

Sample = tuple[float, float]  # (timestamp, Watt)


def compute_rise(samples: list[Sample], start: float, window: float) -> tuple[float, float | None]:
    """Aumento di potenza che ha contribuito a un sovraccarico iniziato a `start`.

    Confronta i valori all'inizio del sovraccarico (o subito dopo, per i sensori
    lenti) con il minimo precedente nella finestra. Un carico acceso e già spento
    prima del sovraccarico quindi non conta. Ritorna (Watt, istante dell'aumento).
    """
    since = start - window
    first = 0
    for index, (ts, _) in enumerate(samples):
        if ts <= since:
            first = index  # ultimo valore noto all'apertura della finestra
    relevant = samples[first:]
    # Indice dell'ultimo campione valido al momento del superamento
    at_start = max((i for i, (ts, _) in enumerate(relevant) if ts <= start), default=0)

    best, best_low, best_index = 0.0, 0, None
    low = 0
    for index, (_, watts) in enumerate(relevant):
        if watts < relevant[low][1]:
            low = index
        if index >= at_start and watts - relevant[low][1] > best:
            best, best_low, best_index = watts - relevant[low][1], low, index
    if best_index is None:
        return 0.0, None

    # L'istante utile è quello in cui è avvenuta la maggior parte dell'aumento
    base = relevant[best_low][1]
    when = next(
        ts for ts, watts in relevant[best_low : best_index + 1] if watts - base >= best / 2
    )
    return best, when


def thin_samples(samples: list[list[float]], limit: int) -> list[list[float]]:
    """Dimezza i punti finché rientrano nel limite, conservando picco ed estremi."""
    while len(samples) > limit:
        peak = max(range(len(samples)), key=lambda i: samples[i][1])
        last = len(samples) - 1
        samples = [s for i, s in enumerate(samples) if i % 2 == 0 or i in (peak, last)]
    return samples


def _iso(timestamp: float) -> str:
    return dt_util.utc_from_timestamp(timestamp).isoformat()


def _timestamp(value: str) -> float:
    parsed: datetime | None = dt_util.parse_datetime(value)
    return parsed.timestamp() if parsed else 0.0


class OverloadLog:
    """Osserva i dispositivi e registra gli episodi di sovraccarico."""

    def __init__(
        self,
        hass: HomeAssistant,
        coordinator: PowerCoordinator,
        entry_id: str,
        config: dict[str, Any],
    ) -> None:
        self.hass = hass
        self.coordinator = coordinator
        self._meters: set[str] = set(config[CONF_POWER_SENSORS])
        self._managed: list[str] = list(config[CONF_MANAGED_ENTITIES])
        self._observed: list[str] = list(config.get(CONF_OBSERVED_ENTITIES) or [])
        self._test_mode: bool = config.get(CONF_TEST_MODE, False)
        self._store: Store = Store(hass, STORAGE_VERSION, LOG_STORAGE_KEY.format(entry_id))

        self._episodes: list[dict[str, Any]] = []  # dal più vecchio al più recente
        self._open: dict[str, Any] | None = None
        self._last_save = 0.0

        # dispositivo -> sensore di potenza (None = consumo non misurato)
        self._devices: dict[str, str | None] = {}
        self._power: dict[str, deque[Sample]] = {}
        self._turned_on: dict[str, float] = {}
        self._total: deque[Sample] = deque()
        self._residual: deque[Sample] = deque()  # totale meno i dispositivi misurati

        self._listeners: set[Callable[[], None]] = set()
        self._unsubs: list[CALLBACK_TYPE] = []

    # ─── Avvio / arresto ─────────────────────────────────────────────────────

    async def async_start(self) -> None:
        """Carica il registro e inizia a osservare i dispositivi."""
        await self._async_load()
        self._discover_devices()
        self._sample_devices()
        self._on_total_update()

        tracked = set(self._devices) | {s for s in self._devices.values() if s}
        if tracked:
            self._unsubs.append(
                async_track_state_change_event(self.hass, tracked, self._on_device_change)
            )
        self._unsubs.append(self.coordinator.async_add_listener(self._on_total_update))
        self._unsubs.append(
            self.hass.bus.async_listen(EVENT_HOMEASSISTANT_STOP, self._async_on_ha_stop)
        )

    async def async_stop(self) -> None:
        """Ferma l'osservazione; un episodio in corso viene chiuso come "fermato"."""
        for unsub in self._unsubs:
            unsub()
        self._unsubs.clear()
        self._close(OUTCOME_STOPPED)
        await self._store.async_save(self._storage_data())

    async def _async_on_ha_stop(self, _event: Event) -> None:
        """Arresto regolare: l'episodio aperto non va scambiato per un blackout."""
        self._close(OUTCOME_STOPPED)
        await self._store.async_save(self._storage_data())

    async def _async_load(self) -> None:
        data = await self._store.async_load() or {}
        self._episodes = list(data.get("episodes", []))
        interrupted = [e for e in self._episodes if e["outcome"] == OUTCOME_OPEN]
        for episode in interrupted:
            _LOGGER.warning(
                "Sovraccarico del %s interrotto da uno spegnimento improvviso: possibile blackout",
                episode["started_at"],
            )
            episode["outcome"] = OUTCOME_INTERRUPTED
            # Fine reale ignota: si usa l'ultimo dato scritto su disco
            episode["ended_at"] = episode["updated_at"]
        if interrupted:
            await self._store.async_save(self._storage_data())

    def _storage_data(self) -> dict[str, Any]:
        return {"episodes": self._episodes}

    @callback
    def _save_now(self) -> None:
        """Scrittura immediata: durante un sovraccarico la corrente può saltare."""
        self._last_save = dt_util.utcnow().timestamp()
        if self._open:
            self._open["updated_at"] = _iso(self._last_save)
        self.hass.async_create_task(self._store.async_save(self._storage_data()))

    # ─── Listener ────────────────────────────────────────────────────────────

    @callback
    def async_add_listener(self, update_callback: Callable[[], None]) -> CALLBACK_TYPE:
        """Notifica quando un episodio inizia, finisce o cambia causa/azioni."""
        self._listeners.add(update_callback)

        @callback
        def remove_listener() -> None:
            self._listeners.discard(update_callback)

        return remove_listener

    @callback
    def _notify(self) -> None:
        for update_callback in list(self._listeners):
            update_callback()

    # ─── Osservazione dei dispositivi ────────────────────────────────────────

    def _discover_devices(self) -> None:
        """Associa a ogni dispositivo il suo sensore, senza contarne uno due volte."""
        used: set[str] = set(self._meters)
        self._devices = {}
        for entity_id in dict.fromkeys(self._managed + self._observed):
            sensor = find_power_sensor(self.hass, entity_id)
            if entity_id.startswith("sensor."):
                if sensor in used:
                    continue  # è il contatore o la misura di un dispositivo già in elenco
            elif sensor in used:
                sensor = None  # es. relè a due canali con un solo sensore trovato
            if sensor:
                used.add(sensor)
            self._devices[entity_id] = sensor
            self._power.setdefault(entity_id, deque())

    def device_power(self, entity_id: str) -> float | None:
        """Consumo attuale in Watt, None se non misurato."""
        sensor = self._devices.get(entity_id)
        return state_to_watts(self.hass.states.get(sensor)) if sensor else None

    def _is_on(self, entity_id: str) -> bool:
        state = self.hass.states.get(entity_id)
        return state is not None and state.state not in OFF_STATES

    def _name(self, entity_id: str) -> str:
        state = self.hass.states.get(entity_id)
        return state.name if state else entity_id

    @staticmethod
    def _append(buffer: deque[Sample], now: float, watts: float) -> None:
        """Aggiunge un campione; tiene sempre l'ultimo valore prima della finestra."""
        buffer.append((now, watts))
        while len(buffer) > 1 and buffer[1][0] < now - LOG_BUFFER_TIME:
            buffer.popleft()

    @callback
    def _sample_devices(self) -> None:
        now = dt_util.utcnow().timestamp()
        for entity_id in self._devices:
            watts = self.device_power(entity_id)
            buffer = self._power[entity_id]
            if watts is not None and (not buffer or buffer[-1][1] != watts):
                self._append(buffer, now, watts)

    @callback
    def _on_device_change(self, event: Event) -> None:
        entity_id = event.data["entity_id"]
        old, new = event.data.get("old_state"), event.data.get("new_state")
        if (
            entity_id in self._devices
            and old is not None
            and new is not None
            and old.state == "off"
            and new.state not in OFF_STATES
        ):
            self._turned_on[entity_id] = dt_util.utcnow().timestamp()
        self._sample_devices()
        if self._open:
            self._analyze()

    @callback
    def _on_total_update(self) -> None:
        data = self.coordinator.data
        if not data or not data.get("available", True):
            return
        now = dt_util.utcnow().timestamp()
        total = data["total_power"]
        self._append(self._total, now, total)
        known = sum(self.device_power(entity_id) or 0 for entity_id in self._devices)
        self._append(self._residual, now, total - known)

        episode = self._open
        if episode is None:
            # Coda del grafico: mostra il consumo che rientra dopo lo sgancio
            last = self._episodes[-1] if self._episodes else None
            if (
                last
                and last["outcome"] == OUTCOME_RESOLVED
                and now - _timestamp(last["ended_at"]) <= LOG_TAIL_TIME
            ):
                self._add_sample(last, now, total)
                self._store.async_delay_save(self._storage_data, LOG_TAIL_TIME)
            return

        episode["peak_power"] = max(episode["peak_power"], total)
        self._add_sample(episode, now, total)
        self._analyze()
        if now - self._last_save >= LOG_SAVE_INTERVAL:
            self._save_now()

    @staticmethod
    def _add_sample(episode: dict[str, Any], now: float, total: float) -> None:
        offset = round(now - _timestamp(episode["started_at"]), 1)
        episode["samples"].append([offset, round(total)])
        episode["samples"] = thin_samples(episode["samples"], LOG_MAX_SAMPLES)

    # ─── Episodi (chiamati dal PowerManager) ─────────────────────────────────

    @callback
    def overload_started(self, threshold: int) -> None:
        """Apre un episodio, o riapre l'ultimo se si è appena concluso."""
        now = dt_util.utcnow().timestamp()
        total = (self.coordinator.data or {}).get("total_power", 0)
        last = self._episodes[-1] if self._episodes else None
        if (
            last
            and last["outcome"] in (OUTCOME_RESOLVED, OUTCOME_STOPPED)
            and now - _timestamp(last["ended_at"]) <= LOG_MERGE_WINDOW
        ):
            # Consumo che oscilla attorno alla soglia: resta un unico episodio
            last["outcome"] = OUTCOME_OPEN
            last["ended_at"] = None
            last["peak_power"] = max(last["peak_power"], total)
            self._open = last
        else:
            before = [
                [round(ts - now, 1), round(watts)]
                for ts, watts in self._total
                if now - LOG_CAUSE_WINDOW <= ts < now
            ]
            self._open = {
                "id": uuid4().hex,
                "started_at": _iso(now),
                "ended_at": None,
                "updated_at": _iso(now),
                "outcome": OUTCOME_OPEN,
                "threshold": threshold,
                "start_power": total,
                "peak_power": total,
                "test_mode": self._test_mode,
                "cause": None,
                "contributors": [],
                "active": [],
                "unidentified_power": 0,
                "actions": [],
                "no_load_available": False,
                "samples": thin_samples(before, LOG_MAX_SAMPLES // 2) + [[0, round(total)]],
            }
            self._episodes.append(self._open)
            del self._episodes[:-LOG_MAX_EPISODES]
            # I grafici sono la parte più pesante del file
            for old in self._episodes[:-LOG_MAX_CHARTS]:
                old["samples"] = []
        self._sample_devices()
        self._analyze()
        self._save_now()
        self._notify()

    @callback
    def overload_ended(self) -> None:
        """Il consumo è rientrato sotto la soglia."""
        if self._open is None:
            return
        self._close(OUTCOME_RESOLVED)
        self._save_now()
        self._notify()

    @callback
    def _close(self, outcome: str) -> None:
        if self._open is None:
            return
        now = _iso(dt_util.utcnow().timestamp())
        self._open.update(outcome=outcome, ended_at=now, updated_at=now)
        self._open = None

    @callback
    def add_action(
        self, action: str, entity_id: str, name: str, power: float | None, error: str | None = None
    ) -> None:
        """Registra uno sgancio riuscito o fallito nell'episodio in corso."""
        if self._open is None:
            return
        record: dict[str, Any] = {
            "type": action,
            "entity_id": entity_id,
            "name": name,
            "power": None if power is None else round(power),
            "at": _iso(dt_util.utcnow().timestamp()),
        }
        if error:
            record["error"] = error
        self._open["actions"].append(record)
        self._save_now()
        self._notify()

    @callback
    def no_load_available(self) -> None:
        """Nessun carico sganciabile: il sovraccarico non può essere risolto da noi."""
        if self._open and not self._open["no_load_available"]:
            self._open["no_load_available"] = True
            self._save_now()
            self._notify()

    # ─── Analisi della causa ─────────────────────────────────────────────────

    @callback
    def _analyze(self) -> None:
        """Aggiorna causa e dispositivi accesi.

        I sensori dei dispositivi possono arrivare dopo il contatore, quindi si
        ricalcola fino al primo sgancio (o per LOG_ANALYSIS_TIME secondi): oltre
        quel punto i valori descrivono già le conseguenze.
        """
        episode = self._open
        if episode is None or episode["actions"]:
            return
        start = _timestamp(episode["started_at"])
        if dt_util.utcnow().timestamp() - start > LOG_ANALYSIS_TIME:
            return

        self._update_active(episode)
        contributors, cause = self._find_cause(
            start, episode["start_power"] - episode["threshold"]
        )
        if cause is None:
            return
        changed = (episode["cause"] or {}).get("entity_id", "") != cause["entity_id"]
        episode["contributors"] = contributors
        episode["cause"] = cause
        if changed:
            self._save_now()
            self._notify()

    def _update_active(self, episode: dict[str, Any]) -> None:
        """Dispositivi accesi, col massimo consumo visto durante il superamento.

        Il massimo conserva anche un carico che l'utente spegne per rientrare.
        """
        active = {item["entity_id"]: item for item in episode["active"]}
        for entity_id, sensor in self._devices.items():
            watts = self.device_power(entity_id)
            if sensor and watts is not None:
                if watts < DEVICE_IDLE_POWER_THRESHOLD:
                    continue
            elif entity_id.startswith("sensor.") or not self._is_on(entity_id):
                continue
            previous = active.get(entity_id, {}).get("power")
            power = max((v for v in (watts, previous) if v is not None), default=None)
            active[entity_id] = {
                "entity_id": entity_id,
                "name": self._name(entity_id),
                "power": None if power is None else round(power),
                "managed": entity_id in self._managed,
            }
        episode["active"] = sorted(active.values(), key=lambda i: i["power"] or 0, reverse=True)
        known = sum(item["power"] or 0 for item in episode["active"])
        episode["unidentified_power"] = max(0, round(episode["peak_power"] - known))

    def _find_cause(
        self, start: float, excess: float
    ) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
        """Aumenti di potenza recenti e, tra questi, la causa probabile.

        `excess` è di quanto il consumo superava la soglia all'inizio.
        """
        since = start - LOG_CAUSE_WINDOW
        rises: list[tuple[float, dict[str, Any]]] = []

        def add(entity_id: str | None, rise: float | None, at: float, estimated: bool) -> None:
            item = {
                "entity_id": entity_id,
                "name": self._name(entity_id) if entity_id else None,
                "rise": None if rise is None else round(rise),
                "at": _iso(at),
                "estimated": estimated,
            }
            rises.append((at, item))

        explained = 0.0
        for entity_id, sensor in self._devices.items():
            if not sensor:
                continue
            rise, at = compute_rise(list(self._power[entity_id]), start, LOG_CAUSE_WINDOW)
            if at is None or rise < LOG_MIN_RISE:
                continue
            # L'accensione è più precisa di un sensore che si aggiorna in ritardo
            turned_on = self._turned_on.get(entity_id)
            if turned_on is not None and since <= turned_on < at:
                at = turned_on
            add(entity_id, rise, at, False)
            explained += rise

        # Aumento che nessun sensore spiega. Il residuo da solo può contenere picchi
        # dovuti a sensori in ritardo: vale solo la parte che manca anche dal totale.
        total_rise, _ = compute_rise(list(self._total), start, LOG_CAUSE_WINDOW)
        residual_rise, residual_at = compute_rise(list(self._residual), start, LOG_CAUSE_WINDOW)
        unexplained = min(total_rise - explained, residual_rise)
        if residual_at is not None and unexplained >= LOG_MIN_RISE:
            # Dispositivi senza misura accesi da poco: sono i candidati
            recent = [
                (entity_id, ts)
                for entity_id, ts in self._turned_on.items()
                if not self._devices[entity_id] and ts >= since
            ]
            for entity_id, ts in recent:
                # Con più candidati l'aumento non è attribuibile a uno solo
                add(entity_id, unexplained if len(recent) == 1 else None, ts, True)
            if not recent:
                add(None, unexplained, residual_at, True)

        if not rises:
            return [], None

        # Causa: l'ultimo aumento prima del superamento senza il quale si restava sotto
        # soglia. Se arriva solo dopo (sensori lenti) vale il primo; se nessuno basta
        # da solo, il maggiore.
        def size(item: dict[str, Any]) -> float:
            return unexplained if item["rise"] is None else item["rise"]

        enough = [(at, item) for at, item in rises if size(item) >= excess]
        before = [pair for pair in enough if pair[0] <= start]
        if before:
            cause = max(before, key=lambda pair: pair[0])[1]
        elif enough:
            cause = min(enough, key=lambda pair: pair[0])[1]
        else:
            cause = max((item for _, item in rises), key=size)

        others = sorted((i for _, i in rises if i is not cause), key=size, reverse=True)
        return [cause, *others], cause

    # ─── Lettura ─────────────────────────────────────────────────────────────

    @property
    def current_cause(self) -> dict[str, Any] | None:
        """Causa dell'episodio in corso."""
        return self._open["cause"] if self._open else None

    def summaries(self) -> list[dict[str, Any]]:
        """Episodi dal più recente, senza i campioni del grafico."""
        return [
            {key: value for key, value in episode.items() if key != "samples"}
            for episode in reversed(self._episodes)
        ]

    def get(self, episode_id: str) -> dict[str, Any] | None:
        return next((e for e in self._episodes if e["id"] == episode_id), None)

    def last_summary(self) -> dict[str, Any] | None:
        """Ultimo episodio in forma compatta, per gli attributi del sensore.

        Niente valori che cambiano a ogni lettura: finirebbero tutti nel database.
        """
        if not self._episodes:
            return None
        episode = self._episodes[-1]
        return {
            key: episode[key]
            for key in ("id", "started_at", "ended_at", "outcome", "threshold", "cause")
        } | {
            "peak_power": None if episode is self._open else episode["peak_power"],
            "actions": len(episode["actions"]),
        }

    async def async_clear(self) -> None:
        """Svuota il registro, conservando un eventuale episodio in corso."""
        self._episodes = [self._open] if self._open else []
        await self._store.async_save(self._storage_data())
        self._notify()
