"""Number entities configurabili: soglia massima e tempo di debounce.

Le modifiche vengono salvate nelle options della config entry; il listener in
__init__.py le applica a caldo a coordinator e manager (nessun reload).
"""
from __future__ import annotations

from typing import Any

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import (
    CONF_DEBOUNCE_TIME,
    CONF_MAX_THRESHOLD,
    DEBOUNCE_STEP,
    DEFAULT_DEBOUNCE,
    DEFAULT_THRESHOLD,
    DOMAIN,
    MAX_DEBOUNCE,
    MAX_THRESHOLD,
    MIN_DEBOUNCE,
    MIN_THRESHOLD,
    THRESHOLD_STEP,
)
from .entity import AvoidBlackoutEntity, ConfigSyncMixin


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    entities = [
        AvoidBlackoutConfigNumber(
            entry,
            key="max_threshold",
            conf_key=CONF_MAX_THRESHOLD,
            default=DEFAULT_THRESHOLD,
            min_value=MIN_THRESHOLD,
            max_value=MAX_THRESHOLD,
            step=THRESHOLD_STEP,
            unit="W",
            icon="mdi:lightning-bolt",
        ),
        AvoidBlackoutConfigNumber(
            entry,
            key="debounce_time",
            conf_key=CONF_DEBOUNCE_TIME,
            default=DEFAULT_DEBOUNCE,
            min_value=MIN_DEBOUNCE,
            max_value=MAX_DEBOUNCE,
            step=DEBOUNCE_STEP,
            unit="s",
            icon="mdi:timer-sand",
        ),
    ]
    async_add_entities(entities)
    hass.data[DOMAIN][entry.entry_id]["config_entities"].extend(entities)


class AvoidBlackoutConfigNumber(ConfigSyncMixin, AvoidBlackoutEntity, NumberEntity):
    """Number legato a una chiave delle options."""

    _platform_domain = "number"
    _attr_mode = NumberMode.BOX

    def __init__(
        self,
        entry: ConfigEntry,
        key: str,
        conf_key: str,
        default: int,
        min_value: int,
        max_value: int,
        step: int,
        unit: str,
        icon: str,
    ) -> None:
        super().__init__(entry, key, f"avoidblackout_{key}")
        self._conf_key = conf_key
        self._attr_translation_key = key
        self._attr_native_min_value = float(min_value)
        self._attr_native_max_value = float(max_value)
        self._attr_native_step = float(step)
        self._attr_native_unit_of_measurement = unit
        self._attr_icon = icon
        config = {**entry.data, **entry.options}
        self._attr_native_value = float(config.get(conf_key, default))

    async def async_set_native_value(self, value: float) -> None:
        self._attr_native_value = float(int(value))
        self.async_write_ha_state()
        options = dict(self._entry.options)
        options[self._conf_key] = int(value)
        self.hass.config_entries.async_update_entry(self._entry, options=options)

    @callback
    def async_refresh_from_config(self, config: dict[str, Any]) -> None:
        value = config.get(self._conf_key)
        if value is None or float(value) == self._attr_native_value:
            return
        self._attr_native_value = float(value)
        self.async_write_ha_state()
