from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import UnitOfPower

from . import DOMAIN
from ._base import PlantEntity


async def async_setup_entry(hass, entry, async_add_entities):
    plant = hass.data[DOMAIN]
    entities = [LoadPower(plant, k, v["name"]) for k, v in plant.loads.items()]
    entities.append(MeterPower(plant))
    async_add_entities(entities)


class _Power(PlantEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.POWER
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_name = "Potenza"


class LoadPower(_Power):
    def __init__(self, plant, key, name):
        super().__init__(plant, key, name, "power")

    @property
    def native_value(self):
        return self.plant.load_power(self.key)


class MeterPower(_Power):
    """sensor.contatore_potenza: potenza totale dell'impianto."""

    def __init__(self, plant):
        super().__init__(plant, "meter", "Contatore", "power")

    @property
    def native_value(self):
        return round(self.plant.total, 1)
