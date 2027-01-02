"""Sensori di AvoidBlackout: stato del sistema e carichi sganciati."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN, STATE_MONITORING, STATE_SHEDDING, STATE_WAITING
from .coordinator import PowerCoordinator
from .entity import AvoidBlackoutEntity
from .power_manager import PowerManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            AvoidBlackoutStatusSensor(entry, data["coordinator"], data["manager"]),
            AvoidBlackoutShedLoadsSensor(entry, data["coordinator"], data["manager"]),
        ]
    )


class _ManagerSensor(AvoidBlackoutEntity, SensorEntity):
    """Sensore aggiornato sia dal coordinator (potenza) sia dal manager (stato)."""

    _platform_domain = "sensor"

    def __init__(
        self,
        entry: ConfigEntry,
        coordinator: PowerCoordinator,
        manager: PowerManager,
        key: str,
        object_id: str,
    ) -> None:
        super().__init__(entry, key, object_id)
        self.coordinator = coordinator
        self.manager = manager

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.manager.async_add_listener(self.async_write_ha_state))
        self.async_on_remove(self.coordinator.async_add_listener(self._on_power_update))

    @callback
    def _on_power_update(self) -> None:
        self.async_write_ha_state()


class AvoidBlackoutStatusSensor(_ManagerSensor):
    """Stato del PowerManager (monitoring / waiting / shedding)."""

    _attr_translation_key = "avoidblackout_status"
    _attr_icon = "mdi:home-lightning-bolt"
    _attr_device_class = "enum"
    _attr_options = [STATE_MONITORING, STATE_WAITING, STATE_SHEDDING]

    def __init__(self, entry, coordinator, manager) -> None:
        # unique_id storico mantenuto per non duplicare l'entità sugli upgrade
        super().__init__(entry, coordinator, manager, "avoidblackout_status", "avoidblackout_status")

    @property
    def native_value(self) -> str:
        return self.manager.state

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        status = self.manager.get_status()
        data = self.coordinator.data or {}
        return {
            "total_power": data.get("total_power", 0),
            "threshold": status["threshold"],
            "is_over_threshold": data.get("is_over_threshold", False),
            "shutdown_entities": status["shutdown_entities"],
            "shed_loads": status["shed_loads"],
            "restore": status["restore"],
            "managed_entities_count": status["managed_entities_count"],
            "test_mode": status["test_mode"],
            "last_overload": self.manager.log.last_summary(),
            "stale_sensors": data.get("stale_sensors", []),
            "entry_id": self._entry.entry_id,
        }


class AvoidBlackoutShedLoadsSensor(_ManagerSensor):
    """Numero di carichi sganciati, con l'elenco negli attributi.

    Pensato per automazioni e template, es.:
      {{ state_attr('sensor.avoidblackout_shed_loads', 'names') }}
    """

    _attr_translation_key = "shed_loads"
    _attr_icon = "mdi:power-plug-off"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, entry, coordinator, manager) -> None:
        super().__init__(entry, coordinator, manager, "shed_loads", "avoidblackout_shed_loads")

    @property
    def native_value(self) -> int:
        return len(self.manager.shed_loads)

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        loads = self.manager.shed_loads
        return {
            "names": ", ".join(load.name for load in loads),
            "entity_ids": [load.entity_id for load in loads],
            "loads": [self.manager.load_info(load) for load in loads],
            "shed_power": round(sum(load.estimated_power for load in loads)),
            "restore": self.manager.restore_status(),
        }
