"""Individuazione e lettura dei sensori di potenza dei singoli dispositivi."""
from __future__ import annotations

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from homeassistant.util.unit_conversion import PowerConverter

from .const import POWER_UNIT_OF_MEASUREMENT


def find_power_sensor(hass: HomeAssistant, entity_id: str) -> str | None:
    """Sensore di potenza associato a un'entità.

    Un sensore è già la propria misura; per gli altri domini si cerca un sensore
    di potenza sullo stesso device.
    """
    if entity_id.startswith("sensor."):
        return entity_id

    registry = er.async_get(hass)
    entity = registry.async_get(entity_id)
    if entity is None or entity.device_id is None:
        return None

    for entry in er.async_entries_for_device(registry, entity.device_id):
        if entry.domain != "sensor":
            continue
        if entry.device_class == "power" or entry.original_device_class == "power":
            return entry.entity_id
        state = hass.states.get(entry.entity_id)
        if state and state.attributes.get("unit_of_measurement") == POWER_UNIT_OF_MEASUREMENT:
            return entry.entity_id
    return None


def state_to_watts(state: State | None) -> float | None:
    """Valore in Watt di un sensore di potenza (converte kW ecc.), None se assente."""
    if state is None or state.state in ("unknown", "unavailable"):
        return None
    try:
        value = float(state.state)
    except (ValueError, TypeError):
        return None
    unit = state.attributes.get("unit_of_measurement")
    if unit in PowerConverter.VALID_UNITS and unit != POWER_UNIT_OF_MEASUREMENT:
        return PowerConverter.convert(value, unit, POWER_UNIT_OF_MEASUREMENT)
    return value
