"""Test di config flow e options flow."""
from __future__ import annotations

from homeassistant import config_entries
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

from custom_components.avoidblackout.const import (
    CONF_MANAGED_ENTITIES,
    CONF_RESTORE_MARGIN,
    CONF_RESTORE_MODE,
    DOMAIN,
)

from .conftest import LOADS, METER


async def test_full_config_flow(hass: HomeAssistant, plant):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["step_id"] == "user"
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"test_mode": False})
    assert result["step_id"] == "sensors"

    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"power_sensors": ["sensor.forno"]}  # inesistente: tollerato
    )
    assert result["step_id"] == "threshold"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"max_threshold": 3300, "debounce_time": 10}
    )
    assert result["step_id"] == "devices"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"managed_entities": list(LOADS)}
    )
    assert result["step_id"] == "restore"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {
            "restore_mode": "smart",
            "min_off_time": 60.0,
            "restore_delay": 5.0,
            "restore_margin": 300.0,
            "restore_stable_time": 30.0,
            "restore_max_attempts": 3.0,
        },
    )
    assert result["step_id"] == "notifications"
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"],
        {"notify_entities": [], "notify_services": [], "notify_persistent": True, "notify_on_restore": True},
    )
    assert result["type"] == FlowResultType.FORM
    assert result["step_id"] == "confirm"
    assert result["description_placeholders"]["devices_count"] == "3"

    result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
    assert result["type"] == FlowResultType.CREATE_ENTRY
    assert result["data"][CONF_RESTORE_MARGIN] == 300
    assert isinstance(result["data"][CONF_RESTORE_MARGIN], int)


async def test_config_flow_rejects_non_power_sensor(hass: HomeAssistant, plant):
    hass.states.async_set("sensor.temperature", 21, {"unit_of_measurement": "°C"})
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {"test_mode": False})
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], {"power_sensors": ["sensor.temperature"]}
    )
    assert result["errors"] == {"base": "invalid_power_sensors"}


async def test_options_flow_menu_restore(hass: HomeAssistant, setup_integration):
    entry = await setup_integration()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    assert result["type"] == FlowResultType.MENU
    assert set(result["menu_options"]) == {"general", "restore", "notifications", "speakers", "messages", "reorder"}

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "restore"}
    )
    manual_field = next(f for f in result["data_schema"].schema if f == "manual_restore_only")
    options = result["data_schema"].schema[manual_field].config["options"]
    assert [o["value"] for o in options] == list(LOADS)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "restore_mode": "timed",
            "min_off_time": 0.0,
            "restore_delay": 2.0,
            "restore_margin": 100.0,
            "restore_stable_time": 10.0,
            "restore_max_attempts": 1.0,
            "manual_restore_only": ["switch.forno"],
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_RESTORE_MODE] == "timed"
    assert entry.options["manual_restore_only"] == ["switch.forno"]
    assert hass.data[DOMAIN][entry.entry_id]["manager"].is_manual_only("switch.forno")
    # Applicato a caldo, senza reload
    assert hass.data[DOMAIN][entry.entry_id]["manager"].restore_mode == "timed"
    assert hass.states.get("select.avoidblackout_restore_mode").state == "timed"


async def test_options_flow_reorder(hass: HomeAssistant, setup_integration):
    entry = await setup_integration()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "reorder"}
    )
    new_order = list(reversed(LOADS))
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {f"pos_{i}": e for i, e in enumerate(new_order)}
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert entry.options[CONF_MANAGED_ENTITIES] == new_order


async def test_options_flow_reorder_duplicate(hass: HomeAssistant, setup_integration):
    entry = await setup_integration()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "reorder"}
    )
    ids = list(LOADS)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"pos_0": ids[0], "pos_1": ids[0], "pos_2": ids[2]}
    )
    assert result["errors"] == {"base": "duplicate_device"}


async def test_threshold_accepts_any_integer(hass: HomeAssistant, setup_integration):
    """Nessun passo forzato: 3950 W deve essere accettato ovunque."""
    entry = await setup_integration()
    result = await hass.config_entries.options.async_init(entry.entry_id)
    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {"next_step_id": "general"}
    )
    threshold_field = next(f for f in result["data_schema"].schema if f == "max_threshold")
    assert result["data_schema"].schema[threshold_field].config["step"] == 1

    result = await hass.config_entries.options.async_configure(
        result["flow_id"],
        {
            "power_sensors": [METER],
            "max_threshold": 3950,
            "debounce_time": 17,
            "managed_entities": list(LOADS),
            "test_mode": False,
        },
    )
    assert result["type"] == FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()
    assert hass.states.get("number.avoidblackout_max_threshold").state == "3950.0"
    assert hass.states.get("number.avoidblackout_max_threshold").attributes["step"] == 1

    await hass.services.async_call(
        "number", "set_value",
        {"entity_id": "number.avoidblackout_max_threshold", "value": 3333},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert entry.options["max_threshold"] == 3333
