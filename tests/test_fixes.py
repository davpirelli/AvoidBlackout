"""Test delle correzioni al comportamento esistente."""
from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.avoidblackout.const import DOMAIN

from .conftest import LOADS, METER


def status(hass: HomeAssistant):
    return hass.states.get("sensor.avoidblackout_status")


async def test_sheds_by_priority(hass: HomeAssistant, plant, setup_integration, legacy_events, advance):
    """Regressione: il flusso base debounce -> sgancio resta invariato."""
    await setup_integration()
    await plant.set("switch.forno", True)
    await plant.set("switch.lavatrice", True)  # 400 + 1800 + 2000 = 4200 W > 3300 W
    assert status(hass).state == "waiting"

    await advance(11)
    assert plant.on["switch.forno"] is False
    assert plant.on["switch.lavatrice"] is True
    assert [e["entity_id"] for e in legacy_events] == ["switch.forno"]
    assert status(hass).state == "monitoring"


async def test_unavailable_sensor_keeps_last_value(hass: HomeAssistant, plant, setup_integration):
    """Un contatore che va unavailable non deve valere 0 W."""
    await setup_integration()
    await plant.set("switch.forno", True)  # 2200 W
    hass.states.async_set(METER, "unavailable")
    await hass.async_block_till_done()

    attrs = status(hass).attributes
    assert attrs["total_power"] == 2200
    assert attrs["stale_sensors"] == [METER]


async def test_overload_detected_while_sensor_unavailable(
    hass: HomeAssistant, plant, setup_integration, advance
):
    """Se il contatore va unavailable durante un sovraccarico, lo sgancio avviene lo stesso."""
    await setup_integration()
    plant.on["switch.forno"] = True
    plant.on["switch.lavatrice"] = True
    plant.publish()  # 4200 W: parte il debounce
    hass.states.async_set(METER, "unavailable")  # il contatore sparisce prima della scadenza
    await hass.async_block_till_done()
    await advance(11)

    # Con 0 W al posto del valore reale lo sgancio non sarebbe mai avvenuto
    assert plant.on["switch.forno"] is False


async def test_no_decision_without_power_data(hass: HomeAssistant, plant, setup_integration):
    """Senza nessun valore valido dai sensori non si sgancia nulla."""
    hass.states.async_set(METER, "unavailable")
    await hass.async_block_till_done()
    await setup_integration()

    hass.states.async_set("sensor.altro_contatore", "unavailable")
    await hass.async_block_till_done()
    assert status(hass).state == "monitoring"
    assert status(hass).attributes["total_power"] == 0
    assert plant.calls == []


async def test_test_mode_does_not_repeat_same_device(
    hass: HomeAssistant, plant, setup_integration, legacy_events, advance
):
    """In modalità test i dispositivi restano accesi: non va scelto sempre il primo."""
    await setup_integration(test_mode=True)
    for entity_id in LOADS:
        plant.on[entity_id] = True
    plant.publish()  # 5400 W, tutti accesi in un colpo
    await hass.async_block_till_done()
    await advance(60, step=1)

    assert plant.calls == []  # in test mode non si spegne nulla davvero
    assert [e["entity_id"] for e in legacy_events] == list(LOADS)


async def test_reload_entry(hass: HomeAssistant, plant, setup_integration):
    """Il reload (es. cambio dispositivi dalle opzioni) non deve fallire."""
    entry = await setup_integration()
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert entry.state is config_entries.ConfigEntryState.LOADED
    assert status(hass).state == "monitoring"


async def test_config_flow_shows_confirm_step(hass: HomeAssistant, plant):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"test_mode": False})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"power_sensors": [METER]}
    )
    # Valori non multipli di 100 W / 5 s sono accettati
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"max_threshold": 3950, "debounce_time": 12}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"managed_entities": list(LOADS)}
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "restore_mode": "off",
            "min_off_time": 180.0,
            "restore_delay": 10.0,
            "restore_margin": 200.0,
            "restore_stable_time": 60.0,
            "restore_max_attempts": 3.0,
        },
    )
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"notify_entities": [], "notify_services": [], "notify_persistent": False, "notify_on_restore": False},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"]["threshold"] == "3950"
    assert result["description_placeholders"]["devices_count"] == "3"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"]["max_threshold"] == 3950
    assert result["data"]["debounce_time"] == 12


async def test_number_entities_accept_any_integer(hass: HomeAssistant, plant, setup_integration):
    await setup_integration()
    threshold = next(
        s for s in hass.states.async_all("number") if s.attributes.get("unit_of_measurement") == "W"
    )
    assert threshold.attributes["step"] == 1
    await hass.services.async_call(
        "number", "set_value", {"entity_id": threshold.entity_id, "value": 3950}, blocking=True
    )
    await hass.async_block_till_done()
    assert status(hass).attributes["threshold"] == 3950
