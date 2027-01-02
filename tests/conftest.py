"""Fixture comuni: un impianto simulato con switch, sensori di potenza e contatore."""
from __future__ import annotations

from datetime import timedelta
from typing import Any
from unittest.mock import patch

import pytest

from homeassistant.core import Context, HomeAssistant, ServiceCall, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import (
    MockConfigEntry,
    async_fire_time_changed,
)

from custom_components.avoidblackout.const import (
    CONF_DEBOUNCE_TIME,
    CONF_MANAGED_ENTITIES,
    CONF_MAX_THRESHOLD,
    CONF_MIN_OFF_TIME,
    CONF_NOTIFY_PERSISTENT,
    CONF_POWER_SENSORS,
    CONF_RESTORE_DELAY,
    CONF_RESTORE_MARGIN,
    CONF_RESTORE_MAX_ATTEMPTS,
    CONF_RESTORE_MODE,
    CONF_RESTORE_STABLE_TIME,
    CONF_TEST_MODE,
    DOMAIN,
    RESTORE_MODE_SMART,
)

METER = "sensor.meter"
# entità -> potenza nominale (W). L'ordine è la priorità di sgancio.
LOADS = {"switch.forno": 1800, "switch.lavatrice": 2000, "switch.boiler": 1200}


@pytest.fixture(autouse=True)
def auto_enable_custom_integrations(enable_custom_integrations):
    """Abilita il caricamento di custom_components nei test."""
    yield


@pytest.fixture(autouse=True)
def skip_frontend(hass: HomeAssistant):
    """La card non si testa qui: evita di caricare frontend/http/lovelace."""
    hass.config.components.update({"frontend", "http", "lovelace", "websocket_api"})

    async def _noop(_hass):
        return None

    with patch("custom_components.avoidblackout._async_register_frontend", _noop):
        yield


class FakePlant:
    """Impianto simulato: il contatore = carico base + carichi accesi."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.base = 400.0
        self.on = {entity_id: False for entity_id in LOADS}
        self.power = dict(LOADS)
        self.calls: list[tuple[str, str]] = []

    def total(self) -> float:
        return self.base + sum(self.power[e] for e, on in self.on.items() if on)

    def publish(self, context: Context | None = None) -> None:
        for entity_id, on in self.on.items():
            name = entity_id.split(".")[1]
            self.hass.states.async_set(
                entity_id, "on" if on else "off", {"friendly_name": name.capitalize()},
                context=context,
            )
            self.hass.states.async_set(
                f"sensor.{name}_power",
                self.power[entity_id] if on else 0,
                {"unit_of_measurement": "W", "device_class": "power"},
            )
        self.hass.states.async_set(METER, self.total(), {"unit_of_measurement": "W"})

    async def set(self, entity_id: str, on: bool) -> None:
        """Cambio "esterno" (utente/altra automazione)."""
        self.on[entity_id] = on
        self.publish()
        await self.hass.async_block_till_done()

    async def set_base(self, watts: float) -> None:
        self.base = watts
        self.publish()
        await self.hass.async_block_till_done()


@pytest.fixture
async def plant(hass: HomeAssistant) -> FakePlant:
    """Crea l'impianto, i device nel registry (switch + sensore potenza) e i servizi switch."""
    fake = FakePlant(hass)

    fake_entry = MockConfigEntry(domain="fakeplant")
    fake_entry.add_to_hass(hass)
    dev_reg = dr.async_get(hass)
    ent_reg = er.async_get(hass)
    for entity_id in LOADS:
        name = entity_id.split(".")[1]
        device = dev_reg.async_get_or_create(
            config_entry_id=fake_entry.entry_id, identifiers={("fakeplant", name)}
        )
        ent_reg.async_get_or_create(
            "switch", "fakeplant", f"{name}_sw", suggested_object_id=name, device_id=device.id
        )
        ent_reg.async_get_or_create(
            "sensor",
            "fakeplant",
            f"{name}_pw",
            suggested_object_id=f"{name}_power",
            device_id=device.id,
            original_device_class="power",
        )

    async def handle(call: ServiceCall) -> None:
        ids = call.data["entity_id"]
        for entity_id in [ids] if isinstance(ids, str) else ids:
            fake.calls.append((call.service, entity_id))
            fake.on[entity_id] = call.service == "turn_on"
        fake.publish(context=call.context)

    hass.services.async_register("switch", "turn_on", handle)
    hass.services.async_register("switch", "turn_off", handle)
    fake.publish()
    await hass.async_block_till_done()
    return fake


def base_config(**overrides: Any) -> dict[str, Any]:
    config = {
        CONF_TEST_MODE: False,
        CONF_POWER_SENSORS: [METER],
        CONF_MAX_THRESHOLD: 3300,
        CONF_DEBOUNCE_TIME: 10,
        CONF_MANAGED_ENTITIES: list(LOADS),
        CONF_RESTORE_MODE: RESTORE_MODE_SMART,
        CONF_MIN_OFF_TIME: 30,
        CONF_RESTORE_DELAY: 1,
        CONF_RESTORE_MARGIN: 200,
        CONF_RESTORE_STABLE_TIME: 20,
        CONF_RESTORE_MAX_ATTEMPTS: 2,
        CONF_NOTIFY_PERSISTENT: False,
    }
    config.update(overrides)
    return config


@pytest.fixture
def setup_integration(hass: HomeAssistant, plant: FakePlant):
    """Factory: crea e carica una config entry di AvoidBlackout."""

    async def _setup(**overrides: Any) -> MockConfigEntry:
        entry = MockConfigEntry(domain=DOMAIN, data=base_config(**overrides), version=1)
        entry.add_to_hass(hass)
        assert await hass.config_entries.async_setup(entry.entry_id)
        await hass.async_block_till_done()
        return entry

    return _setup


@pytest.fixture
def advance(hass: HomeAssistant, freezer):
    """Fa avanzare il tempo a passi (come i tick reali) eseguendo i timer scaduti."""

    async def _advance(seconds: float, step: float = 5) -> None:
        remaining = seconds
        while remaining > 0:
            delta = min(step, remaining)
            freezer.tick(timedelta(seconds=delta))
            async_fire_time_changed(hass)
            await hass.async_block_till_done()
            remaining -= delta

    return _advance


@pytest.fixture
def events(hass: HomeAssistant):
    """Raccoglie gli eventi avoidblackout_* dal bus."""
    collected: list[tuple[str, dict]] = []

    @callback
    def _listener(event) -> None:
        if event.event_type.startswith("avoidblackout_"):
            collected.append((event.event_type, dict(event.data)))

    hass.bus.async_listen("*", _listener)
    return collected


@pytest.fixture
def legacy_events(hass: HomeAssistant):
    """Raccoglie gli eventi powermanager_load_shedding (compatibilità)."""
    collected: list[dict] = []

    @callback
    def _listener(event) -> None:
        collected.append(dict(event.data))

    hass.bus.async_listen("powermanager_load_shedding", _listener)
    return collected
