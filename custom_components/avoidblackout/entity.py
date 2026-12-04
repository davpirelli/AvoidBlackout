"""Classi base condivise dalle entità di AvoidBlackout."""
from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import Entity

from .const import DEVICE_NAME, DOMAIN


class AvoidBlackoutEntity(Entity):
    """Entità collegata al device virtuale AvoidBlackout PowerManager."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, entry: ConfigEntry, key: str, object_id: str | None = None) -> None:
        self._entry = entry
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=DEVICE_NAME,
            manufacturer="AvoidBlackout",
            model="PowerManager",
        )
        if object_id:
            # entity_id prevedibile per le nuove installazioni (es. sensor.avoidblackout_status);
            # le installazioni esistenti mantengono quello già registrato.
            self.entity_id = f"{self._platform_domain}.{object_id}"

    _platform_domain: str = ""


class ConfigSyncMixin:
    """Entità di configurazione da risincronizzare quando cambiano le options."""

    @callback
    def async_refresh_from_config(self, config: dict[str, Any]) -> None:
        raise NotImplementedError
