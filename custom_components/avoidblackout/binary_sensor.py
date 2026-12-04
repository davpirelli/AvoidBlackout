"""Binary sensor di sovraccarico: on quando il consumo supera la soglia."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .entity import AvoidBlackoutEntity


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    data = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([AvoidBlackoutOverloadBinarySensor(entry, data["coordinator"])])


class AvoidBlackoutOverloadBinarySensor(AvoidBlackoutEntity, BinarySensorEntity):
    _platform_domain = "binary_sensor"
    _attr_translation_key = "overload"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, entry: ConfigEntry, coordinator) -> None:
        super().__init__(entry, "overload", "avoidblackout_overload")
        self.coordinator = coordinator

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.coordinator.async_add_listener(self._on_update))

    @callback
    def _on_update(self) -> None:
        self.async_write_ha_state()

    @property
    def is_on(self) -> bool:
        return bool((self.coordinator.data or {}).get("is_over_threshold"))

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        return {
            "total_power": data.get("total_power", 0),
            "threshold": self.coordinator.threshold,
        }
