"""PowerCoordinator per monitoraggio real-time dei sensori di potenza."""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.util import dt as dt_util

from .const import CONF_MAX_THRESHOLD, CONF_POWER_SENSORS, DOMAIN

_LOGGER = logging.getLogger(__name__)


class PowerCoordinator(DataUpdateCoordinator):
    """Coordinator per monitorare i sensori di potenza in tempo reale.

    Usa un approccio event-driven (non polling) per massimizzare performance e reattività.

    Se un sensore diventa `unknown`/`unavailable` viene usato il suo ultimo valore
    noto: contarlo come 0 W sottostimerebbe il consumo proprio quando serve
    protezione. Se nessun sensore ha mai avuto un valore, `available` è False e il
    manager non prende decisioni.
    """

    def __init__(self, hass: HomeAssistant, config: dict[str, Any]) -> None:
        """Inizializza il coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=None,  # Event-driven, no polling
        )
        self._power_sensors: list[str] = list(config[CONF_POWER_SENSORS])
        self._threshold = config[CONF_MAX_THRESHOLD]
        self._last_known: dict[str, float] = {}
        self._unsubscribe = None
        _LOGGER.debug(
            "PowerCoordinator inizializzato con %d sensori, soglia %dW",
            len(self._power_sensors),
            self._threshold,
        )

    @property
    def threshold(self) -> int:
        """Soglia corrente in Watt."""
        return self._threshold

    async def async_start(self) -> None:
        """Avvia il monitoring dei sensori."""
        self._unsubscribe = async_track_state_change_event(
            self.hass,
            self._power_sensors,
            self._handle_state_change,
        )
        self.data = self._calculate_total_power()
        _LOGGER.info("Monitoring avviato per %d sensori", len(self._power_sensors))

    async def async_stop(self) -> None:
        """Ferma il monitoring e rimuove i listener."""
        if self._unsubscribe:
            self._unsubscribe()
            self._unsubscribe = None
            _LOGGER.info("Monitoring fermato")

    @callback
    def _handle_state_change(self, event: Event) -> None:
        """Callback chiamato quando uno dei sensori cambia stato."""
        if event.data.get("new_state") is None:
            return
        self.async_refresh_power()

    @callback
    def async_refresh_power(self) -> None:
        """Ricalcola la potenza totale e notifica i listener."""
        self.async_set_updated_data(self._calculate_total_power())

    @callback
    def _calculate_total_power(self) -> dict[str, Any]:
        """Calcola la potenza totale da tutti i sensori."""
        total = 0.0
        sensor_values: dict[str, float | None] = {}
        stale_sensors: list[str] = []
        any_value = False

        for entity_id in self._power_sensors:
            state = self.hass.states.get(entity_id)
            value: float | None = None

            if state is not None and state.state not in ("unknown", "unavailable"):
                try:
                    value = float(state.state)
                    self._last_known[entity_id] = value
                except (ValueError, TypeError):
                    _LOGGER.warning(
                        "Valore non numerico per %s: %s", entity_id, state.state
                    )

            if value is None and entity_id in self._last_known:
                # Sensore temporaneamente non disponibile: usa l'ultimo valore noto
                value = self._last_known[entity_id]
                stale_sensors.append(entity_id)

            sensor_values[entity_id] = value
            if value is not None:
                total += value
                any_value = True

        is_over_threshold = any_value and total > self._threshold

        _LOGGER.debug(
            "Potenza totale: %.1fW (soglia %dW, superata=%s, sensori stale=%s)",
            total,
            self._threshold,
            is_over_threshold,
            stale_sensors,
        )

        return {
            "total_power": round(total, 1),
            "sensor_values": sensor_values,
            "stale_sensors": stale_sensors,
            "available": any_value,
            "last_update": dt_util.utcnow(),
            "is_over_threshold": is_over_threshold,
        }

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch data - chiamato solo manualmente o al setup iniziale."""
        return self._calculate_total_power()

    @callback
    def update_threshold(self, new_threshold: int) -> None:
        """Aggiorna la soglia massima e ricalcola."""
        if new_threshold == self._threshold:
            return
        _LOGGER.info("Soglia aggiornata: %dW -> %dW", self._threshold, new_threshold)
        self._threshold = new_threshold
        self.async_refresh_power()
