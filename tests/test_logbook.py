"""Test delle descrizioni del logbook."""
from __future__ import annotations

from homeassistant.core import Event, HomeAssistant

from custom_components.avoidblackout.const import (
    EVENT_LOAD_RESTORED,
    EVENT_LOAD_SHED,
    EVENT_OVERLOAD_STARTED,
)
from custom_components.avoidblackout.logbook import async_describe_events


def _describers(hass: HomeAssistant) -> dict:
    found = {}
    async_describe_events(hass, lambda domain, event, fn: found.__setitem__(event, fn))
    return found


async def test_shed_description_names_load(hass: HomeAssistant):
    hass.config.language = "it"
    describe = _describers(hass)[EVENT_LOAD_SHED]
    entry = describe(
        Event(
            EVENT_LOAD_SHED,
            {
                "entity_id": "switch.forno",
                "name": "Forno",
                "power": 1800.0,
                "total_before": 3400.0,
                "total_power": 1600.0,
                "threshold": 3300,
            },
        )
    )
    assert entry["entity_id"] == "switch.forno"
    assert entry["message"] == "sganciato da AvoidBlackout (1800 W): consumo 3400 W, soglia 3300 W"


async def test_restored_description_lists_remaining(hass: HomeAssistant):
    hass.config.language = "it"
    describe = _describers(hass)[EVENT_LOAD_RESTORED]
    entry = describe(
        Event(
            EVENT_LOAD_RESTORED,
            {"entity_id": "switch.forno", "name": "Forno", "source": "automatic", "shed_loads": ["Lavatrice"]},
        )
    )
    assert entry["message"] == "riacceso automaticamente da AvoidBlackout · ancora sganciati: Lavatrice"


async def test_overload_description_english(hass: HomeAssistant):
    hass.config.language = "en"
    describe = _describers(hass)[EVENT_OVERLOAD_STARTED]
    entry = describe(Event(EVENT_OVERLOAD_STARTED, {"total_power": 4200.0, "threshold": 3300, "test_mode": True}))
    assert entry["name"] == "AvoidBlackout"
    assert "entity_id" not in entry
    assert entry["message"] == "detected an overload: 4200 W over the 3300 W threshold [TEST]"
