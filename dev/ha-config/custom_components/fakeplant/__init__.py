"""Impianto elettrico simulato per testare AvoidBlackout.

Crea un device per ogni carico (switch + sensore potenza + potenza nominale)
e un device "Contatore" con la potenza totale = carico base + carichi accesi.
Spegnendo un carico il contatore scende davvero: utile per testare il ripristino.
"""
from __future__ import annotations

from homeassistant.config_entries import SOURCE_IMPORT, ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_send

DOMAIN = "fakeplant"
SIGNAL_UPDATE = "fakeplant_update"
PLATFORMS = [Platform.SWITCH, Platform.SENSOR, Platform.NUMBER, Platform.NOTIFY]

# chiave, nome, potenza nominale (W), acceso all'avvio
LOADS = [
    ("forno", "Forno", 1800, False),
    ("lavatrice", "Lavatrice", 2000, False),
    ("boiler", "Boiler", 1200, True),
    ("pompa_calore", "Pompa di calore", 1500, False),
    ("asciugatrice", "Asciugatrice", 2200, False),
]


class Plant:
    """Stato condiviso dell'impianto simulato."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.base_load = 400.0
        self.loads = {
            key: {"name": name, "nominal": float(w), "on": on}
            for key, name, w, on in LOADS
        }

    def load_power(self, key: str) -> float:
        load = self.loads[key]
        return load["nominal"] if load["on"] else 0.0

    @property
    def total(self) -> float:
        return self.base_load + sum(self.load_power(k) for k in self.loads)

    @callback
    def changed(self) -> None:
        async_dispatcher_send(self.hass, SIGNAL_UPDATE)


def device_info(key: str, name: str) -> dict:
    return {
        "identifiers": {(DOMAIN, key)},
        "name": name,
        "manufacturer": "FakePlant",
        "model": "Carico simulato" if key != "meter" else "Contatore simulato",
    }


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    if DOMAIN in config and not hass.config_entries.async_entries(DOMAIN):
        hass.async_create_task(
            hass.config_entries.flow.async_init(
                DOMAIN, context={"source": SOURCE_IMPORT}, data={}
            )
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data[DOMAIN] = Plant(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data.pop(DOMAIN, None)
    return ok
