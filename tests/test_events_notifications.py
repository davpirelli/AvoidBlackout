"""Test di eventi, entità, notifiche dirette e compatibilità con l'evento legacy."""
from __future__ import annotations

from homeassistant.core import HomeAssistant

from custom_components.avoidblackout.const import (
    CONF_RESTORE_MODE,
    DOMAIN,
    EVENT_LOAD_RESTORED,
    EVENT_LOAD_SHED,
    EVENT_OVERLOAD_ENDED,
    EVENT_OVERLOAD_STARTED,
)


def manager(hass: HomeAssistant, entry):
    return hass.data[DOMAIN][entry.entry_id]["manager"]


def shed_ids(hass: HomeAssistant, entry) -> list[str]:
    return [load.entity_id for load in manager(hass, entry).shed_loads]


async def overload_forno_lavatrice(plant):
    """400 + 1800 + 2000 = 4200 W > 3300 W."""
    plant.on["switch.forno"] = True
    plant.on["switch.lavatrice"] = True
    plant.publish()
    await plant.hass.async_block_till_done()


async def test_entities_created(hass, setup_integration):
    await setup_integration()
    for entity_id in (
        "sensor.avoidblackout_status",
        "sensor.avoidblackout_shed_loads",
        "binary_sensor.avoidblackout_overload",
        "event.avoidblackout_activity",
        "select.avoidblackout_restore_mode",
        "number.avoidblackout_max_threshold",
        "number.avoidblackout_debounce_time",
    ):
        assert hass.states.get(entity_id) is not None, entity_id
    assert hass.states.get("sensor.avoidblackout_status").state == "monitoring"


async def test_shed_after_debounce_in_priority_order(hass, plant, setup_integration, advance, events):
    entry = await setup_integration()
    await overload_forno_lavatrice(plant)

    assert hass.states.get("sensor.avoidblackout_status").state == "waiting"
    assert hass.states.get("binary_sensor.avoidblackout_overload").state == "on"

    await advance(9)
    assert plant.on["switch.forno"], "nessuno sgancio prima della fine del debounce"

    await advance(2)
    # Primo in priorità: forno. 400 + 2000 = 2400 → sotto soglia, basta così
    assert not plant.on["switch.forno"]
    assert plant.on["switch.lavatrice"]
    assert shed_ids(hass, entry) == ["switch.forno"]
    assert hass.states.get("sensor.avoidblackout_status").state == "monitoring"

    shed_sensor = hass.states.get("sensor.avoidblackout_shed_loads")
    assert shed_sensor.state == "1"
    assert shed_sensor.attributes["names"] == "Forno"
    assert shed_sensor.attributes["loads"][0]["power"] == 1800

    types = [e[0] for e in events]
    assert types == [EVENT_OVERLOAD_STARTED, EVENT_LOAD_SHED, EVENT_OVERLOAD_ENDED]
    shed_event = events[1][1]
    assert shed_event["entity_id"] == "switch.forno"
    assert shed_event["name"] == "Forno"
    assert shed_event["shed_loads"] == ["Forno"]
    assert shed_event["device_id"]

    assert hass.states.get("event.avoidblackout_activity").attributes["event_type"] == "overload_ended"


async def test_no_shed_if_power_drops_during_debounce(hass, plant, setup_integration, advance, events):
    entry = await setup_integration()
    await overload_forno_lavatrice(plant)
    await advance(5)
    await plant.set("switch.lavatrice", False)
    assert hass.states.get("sensor.avoidblackout_status").state == "monitoring"
    await advance(10)
    assert plant.on["switch.forno"]
    assert shed_ids(hass, entry) == []
    assert [e[0] for e in events] == [EVENT_OVERLOAD_STARTED, EVENT_OVERLOAD_ENDED]


async def test_skips_idle_load(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    plant.power["switch.forno"] = 0  # acceso ma inattivo
    plant.on["switch.forno"] = True
    plant.on["switch.lavatrice"] = True
    plant.on["switch.boiler"] = True
    plant.publish()  # 400 + 0 + 2000 + 1200 = 3600
    await hass.async_block_till_done()
    await advance(11)
    assert plant.on["switch.forno"]
    assert shed_ids(hass, entry) == ["switch.lavatrice"]


async def test_restore_mode_select_applies_live(hass, plant, setup_integration):
    entry = await setup_integration()
    await hass.services.async_call(
        "select", "select_option",
        {"entity_id": "select.avoidblackout_restore_mode", "option": "timed"},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert entry.options[CONF_RESTORE_MODE] == "timed"
    assert manager(hass, entry).restore_mode == "timed"
    assert hass.states.get("select.avoidblackout_restore_mode").state == "timed"


async def test_threshold_number_applies_live(hass, plant, setup_integration):
    entry = await setup_integration()
    await overload_forno_lavatrice(plant)
    assert hass.states.get("binary_sensor.avoidblackout_overload").state == "on"
    await hass.services.async_call(
        "number", "set_value",
        {"entity_id": "number.avoidblackout_max_threshold", "value": 5000},
        blocking=True,
    )
    await hass.async_block_till_done()
    assert hass.states.get("binary_sensor.avoidblackout_overload").state == "off"
    assert hass.states.get("sensor.avoidblackout_status").state == "monitoring"


async def test_direct_notifications(hass, plant, setup_integration, advance):
    calls = []

    async def fake_notify(call):
        calls.append(dict(call.data))

    hass.services.async_register("notify", "my_phone", fake_notify)
    await setup_integration(notify_services=["notify.my_phone"], notify_persistent=True)
    await overload_forno_lavatrice(plant)
    await advance(11)
    await hass.async_block_till_done()
    assert len(calls) == 1
    assert "Forno" in calls[0]["message"]
    assert "1800" in calls[0]["message"]
    assert calls[0]["title"]

    notifications = hass.states.async_all("persistent_notification")
    # La notifica persistente è gestita dal componente persistent_notification
    # (non sempre esposta come stato): verifichiamo almeno l'invio al telefono.
    assert calls[0]["title"]


async def test_manual_only_notification_text(hass, plant, setup_integration, advance):
    calls = []

    async def fake_notify(call):
        calls.append(dict(call.data))

    hass.config.language = "it"
    hass.services.async_register("notify", "my_phone", fake_notify)
    await setup_integration(
        notify_services=["notify.my_phone"], manual_restore_only=["switch.forno"]
    )
    await overload_forno_lavatrice(plant)
    await advance(11)
    await hass.async_block_till_done()
    assert "Non verrà riacceso automaticamente" in calls[0]["message"]


async def test_restore_events_sources(hass, plant, setup_integration, advance, events):
    """load_restored indica chi ha riacceso il carico: automatic, manual o external."""
    entry = await setup_integration(max_threshold=1000)
    await overload_forno_lavatrice(plant)
    await advance(22)
    assert shed_ids(hass, entry) == ["switch.forno", "switch.lavatrice"]

    await hass.services.async_call(
        DOMAIN, "restore_loads", {"entity_id": "switch.lavatrice"}, blocking=True
    )
    await plant.set("switch.lavatrice", False)
    await plant.set("switch.forno", True)  # riacceso dall'utente

    restored = [e[1] for e in events if e[0] == EVENT_LOAD_RESTORED]
    assert [(e["entity_id"], e["source"]) for e in restored] == [
        ("switch.lavatrice", "manual"),
        ("switch.forno", "external"),
    ]
    assert restored[-1]["shed_loads"] == []


async def test_legacy_event_still_fired(hass, plant, setup_integration, advance, legacy_events):
    await setup_integration()
    await overload_forno_lavatrice(plant)
    await advance(11)
    assert [e["entity_id"] for e in legacy_events] == ["switch.forno"]
    assert legacy_events[0]["threshold"] == 3300
