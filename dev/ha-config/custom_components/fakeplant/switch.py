from homeassistant.components.switch import SwitchEntity

from . import DOMAIN
from ._base import PlantEntity


async def async_setup_entry(hass, entry, async_add_entities):
    plant = hass.data[DOMAIN]
    async_add_entities(LoadSwitch(plant, k, v["name"]) for k, v in plant.loads.items())


class LoadSwitch(PlantEntity, SwitchEntity):
    _attr_name = None  # usa il nome del device → switch.forno

    def __init__(self, plant, key, name):
        super().__init__(plant, key, name, "switch")

    @property
    def is_on(self):
        return self.plant.loads[self.key]["on"]

    async def async_turn_on(self, **kwargs):
        self.plant.loads[self.key]["on"] = True
        self.plant.changed()

    async def async_turn_off(self, **kwargs):
        self.plant.loads[self.key]["on"] = False
        self.plant.changed()
