"""Event entity: registra ogni sgancio, ripristino e inizio/fine sovraccarico."""
from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import EVENT_TYPES, SIGNAL_EVENT
from .entity import AvoidBlackoutEntity

# Attributi dell'evento esposti sull'entità (gli altri restano sul bus)
EXPOSED_KEYS = (
    "entity_id",
    "name",
    "power",
    "source",
    "attempts",
    "cause",
    "cause_entity_id",
    "cause_power",
    "total_power",
    "threshold",
    "shed_loads",
    "test_mode",
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    async_add_entities([AvoidBlackoutEventEntity(entry)])


class AvoidBlackoutEventEntity(AvoidBlackoutEntity, EventEntity):
    _platform_domain = "event"
    _attr_translation_key = "activity"
    _attr_event_types = EVENT_TYPES

    def __init__(self, entry: ConfigEntry) -> None:
        super().__init__(entry, "activity", "avoidblackout_activity")

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, SIGNAL_EVENT.format(self._entry.entry_id), self._on_event
            )
        )

    @callback
    def _on_event(self, event_type: str, payload: dict[str, Any]) -> None:
        attrs = {key: payload[key] for key in EXPOSED_KEYS if key in payload}
        # "entity_id" è riservato negli attributi di stato: rinominato
        if "entity_id" in attrs:
            attrs["load_entity_id"] = attrs.pop("entity_id")
        self._trigger_event(event_type, attrs)
        self.async_write_ha_state()
