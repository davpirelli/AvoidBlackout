"""Entità base che si aggiorna al segnale dell'impianto."""
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from . import DOMAIN, SIGNAL_UPDATE, device_info


class PlantEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, plant, key: str, dev_name: str, suffix: str) -> None:
        self.plant = plant
        self.key = key
        self._attr_unique_id = f"{DOMAIN}_{key}_{suffix}"
        self._attr_device_info = device_info(key, dev_name)

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(
            async_dispatcher_connect(self.hass, SIGNAL_UPDATE, self.async_write_ha_state)
        )
