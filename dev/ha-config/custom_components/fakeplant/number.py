from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import EntityCategory, UnitOfPower

from . import DOMAIN
from ._base import PlantEntity


async def async_setup_entry(hass, entry, async_add_entities):
    plant = hass.data[DOMAIN]
    entities = [NominalPower(plant, k, v["name"]) for k, v in plant.loads.items()]
    entities.append(BaseLoad(plant))
    async_add_entities(entities)


class _Watt(PlantEntity, NumberEntity):
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_native_min_value = 0
    _attr_native_max_value = 6000
    _attr_native_step = 50
    _attr_mode = NumberMode.SLIDER


class NominalPower(_Watt):
    """Consumo del carico quando è acceso (0 = acceso ma inattivo)."""

    _attr_name = "Potenza nominale"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, plant, key, name):
        super().__init__(plant, key, name, "nominal")

    @property
    def native_value(self):
        return self.plant.loads[self.key]["nominal"]

    async def async_set_native_value(self, value):
        self.plant.loads[self.key]["nominal"] = value
        self.plant.changed()


class BaseLoad(_Watt):
    """number.contatore_carico_base: consumi non gestiti della casa."""

    _attr_name = "Carico base"

    def __init__(self, plant):
        super().__init__(plant, "meter", "Contatore", "base")

    @property
    def native_value(self):
        return self.plant.base_load

    async def async_set_native_value(self, value):
        self.plant.base_load = value
        self.plant.changed()
