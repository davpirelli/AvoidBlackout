"""Select per cambiare a caldo la modalità di ripristino automatico."""
from __future__ import annotations

from typing import Any

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import CONF_RESTORE_MODE, DEFAULT_RESTORE_MODE_LEGACY, DOMAIN, RESTORE_MODES
from .entity import AvoidBlackoutEntity, ConfigSyncMixin


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    entity = AvoidBlackoutRestoreModeSelect(entry)
    async_add_entities([entity])
    hass.data[DOMAIN][entry.entry_id]["config_entities"].append(entity)


class AvoidBlackoutRestoreModeSelect(ConfigSyncMixin, AvoidBlackoutEntity, SelectEntity):
    _platform_domain = "select"
    _attr_translation_key = "restore_mode"
    _attr_icon = "mdi:restore"
    _attr_options = RESTORE_MODES
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "restore_mode", "avoidblackout_restore_mode")
        config = {**entry.data, **entry.options}
        self._attr_current_option = config.get(CONF_RESTORE_MODE, DEFAULT_RESTORE_MODE_LEGACY)

    async def async_select_option(self, option: str) -> None:
        self._attr_current_option = option
        self.async_write_ha_state()
        options = dict(self._entry.options)
        options[CONF_RESTORE_MODE] = option
        self.hass.config_entries.async_update_entry(self._entry, options=options)

    @callback
    def async_refresh_from_config(self, config: dict[str, Any]) -> None:
        option = config.get(CONF_RESTORE_MODE, DEFAULT_RESTORE_MODE_LEGACY)
        if option != self._attr_current_option:
            self._attr_current_option = option
            self.async_write_ha_state()
