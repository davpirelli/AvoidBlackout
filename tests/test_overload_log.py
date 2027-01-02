"""Test del registro dei sovraccarichi e delle API del pannello."""
from __future__ import annotations

from unittest.mock import MagicMock

import pytest

from homeassistant.const import EVENT_HOMEASSISTANT_STOP
from homeassistant.exceptions import Unauthorized
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.avoidblackout.const import (
    DOMAIN,
    EVENT_LOAD_SHED,
    LOG_STORAGE_KEY,
)
from custom_components.avoidblackout.power_history import async_get_power_history, merge_readings
from custom_components.avoidblackout.overload_log import compute_rise, thin_samples

from .conftest import LOADS, METER


def log(hass, entry):
    return hass.data[DOMAIN][entry.entry_id]["log"]


def ws(hass, command, is_admin=True, **msg):
    """Esegue un comando websocket con una connessione finta."""
    connection = MagicMock()
    connection.user.is_admin = is_admin
    handler, _ = hass.data["websocket_api"][f"avoidblackout/{command}"]
    handler(hass, connection, {"id": 1, "type": f"avoidblackout/{command}", **msg})
    return connection


def ws_result(hass, command, **msg):
    return ws(hass, command, **msg).send_result.call_args.args[1]


# ─── Funzioni di calcolo ────────────────────────────────────────────────────


def test_rise_ignores_load_already_off():
    """Un carico acceso e spento prima del superamento non è la causa."""
    assert compute_rise([(0, 0), (50, 2000), (90, 0)], start=100, window=180) == (0.0, None)


def test_rise_accepts_sensor_that_updates_late():
    assert compute_rise([(0, 0), (110, 1800)], start=100, window=180) == (1800, 110)


def test_rise_ignores_increase_before_window():
    """Acceso da molto: consuma tanto ma non ha fatto superare la soglia."""
    assert compute_rise([(0, 0), (10, 2000)], start=1000, window=180) == (0.0, None)


def test_thin_samples_keeps_peak_and_ends():
    samples = [[i, 100] for i in range(1000)]
    samples[333][1] = 5000
    thinned = thin_samples(samples, 240)
    assert len(thinned) <= 240
    assert [333, 5000] in thinned
    assert thinned[0][0] == 0 and thinned[-1][0] == 999


# ─── Episodi ────────────────────────────────────────────────────────────────


async def test_episode_records_cause_active_and_action(
    hass, plant, setup_integration, advance, events
):
    entry = await setup_integration()
    await plant.set("switch.forno", True)
    await advance(300)
    await plant.set("switch.lavatrice", True)  # 4200 W: è lei a far superare la soglia
    await advance(11)

    [episode] = log(hass, entry).summaries()
    assert episode["outcome"] == "resolved"
    assert episode["threshold"] == 3300
    assert episode["peak_power"] == 4200
    assert episode["cause"]["entity_id"] == "switch.lavatrice"
    assert episode["cause"]["rise"] == 2000
    assert [(a["name"], a["power"]) for a in episode["active"]] == [
        ("Lavatrice", 2000),
        ("Forno", 1800),
    ]
    assert episode["unidentified_power"] == 400
    assert [(a["type"], a["entity_id"]) for a in episode["actions"]] == [("shed", "switch.forno")]

    shed = next(data for name, data in events if name == EVENT_LOAD_SHED)
    assert shed["cause"] == "Lavatrice" and shed["cause_power"] == 2000

    last = hass.states.get("sensor.avoidblackout_status").attributes["last_overload"]
    assert last["cause"]["name"] == "Lavatrice"
    assert last["peak_power"] == 4200


async def test_cause_is_the_load_that_crossed_the_threshold(
    hass, plant, setup_integration, advance
):
    """Un carico maggiore acceso poco prima, ma ancora sotto soglia, non è la causa."""
    await plant.set_base(600)
    entry = await setup_integration()
    await plant.set("switch.lavatrice", True)  # 2600 W
    await advance(40)
    await plant.set("switch.boiler", True)  # 3800 W
    await advance(2)
    await plant.set("switch.forno", True)  # già oltre soglia: aggrava, non causa
    [episode] = log(hass, entry).summaries()
    assert episode["cause"]["name"] == "Boiler"
    assert [c["name"] for c in episode["contributors"]] == ["Boiler", "Lavatrice", "Forno"]


async def test_small_load_does_not_hide_the_real_cause(hass, plant, setup_integration, advance):
    """Un aumento troppo piccolo per spiegare il superamento non è la causa."""
    plant.power["switch.boiler"] = 60
    entry = await setup_integration()
    await plant.set("switch.forno", True)
    await advance(300)
    plant.on["switch.lavatrice"] = plant.on["switch.boiler"] = True
    plant.publish()
    await hass.async_block_till_done()
    [episode] = log(hass, entry).summaries()
    assert episode["cause"]["name"] == "Lavatrice"


async def test_unmonitored_device_beats_earlier_load(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    await plant.set("switch.lavatrice", True)  # 2400 W
    await advance(40)
    await plant.set_base(1700)  # +1300 W non spiegati: 3700 W
    [episode] = log(hass, entry).summaries()
    assert episode["cause"]["entity_id"] is None
    assert episode["cause"]["rise"] == 1300


async def test_late_device_sensor_replaces_unidentified(hass, plant, setup_integration, advance):
    """Il contatore si aggiorna prima del sensore del dispositivo."""
    attrs = {"unit_of_measurement": "W", "friendly_name": "Piano"}
    hass.states.async_set("sensor.piano", "0", attrs)
    entry = await setup_integration(observed_entities=["sensor.piano"])
    await plant.set("switch.forno", True)
    await advance(300)
    await plant.set_base(1900)
    assert log(hass, entry).summaries()[0]["cause"]["entity_id"] is None
    await advance(4)
    hass.states.async_set("sensor.piano", "1500", attrs)
    await hass.async_block_till_done()
    [episode] = log(hass, entry).summaries()
    assert episode["cause"]["name"] == "Piano"
    assert len(episode["contributors"]) == 1


async def test_unidentified_cause(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    await plant.set("switch.forno", True)
    await advance(300)
    await plant.set_base(2000)  # +1600 W che nessun sensore spiega
    [episode] = log(hass, entry).summaries()
    assert episode["cause"]["entity_id"] is None
    assert episode["cause"]["rise"] == 1600


async def test_observed_sensor_is_cause_but_never_shed(hass, plant, setup_integration, advance):
    attrs = {"unit_of_measurement": "kW", "friendly_name": "Piano cottura"}
    hass.states.async_set("sensor.piano", "0", attrs)
    entry = await setup_integration(observed_entities=["sensor.piano", METER])
    await plant.set("switch.forno", True)
    await advance(300)
    hass.states.async_set("sensor.piano", "1.5", attrs)
    await plant.set_base(1900)
    await advance(11)

    [episode] = log(hass, entry).summaries()
    assert episode["cause"]["name"] == "Piano cottura"
    assert episode["cause"]["rise"] == 1500
    # Il contatore, anche se scelto per errore, non compare tra i dispositivi
    assert {a["entity_id"] for a in episode["active"]} == {"switch.forno", "sensor.piano"}
    assert plant.calls == [("turn_off", "switch.forno")]


async def test_unmeasured_switch_estimated(hass, plant, setup_integration, advance):
    hass.states.async_set("switch.phon", "off", {"friendly_name": "Phon"})
    entry = await setup_integration(observed_entities=["switch.phon"])
    await plant.set("switch.forno", True)
    await advance(300)
    hass.states.async_set("switch.phon", "on", {"friendly_name": "Phon"})
    await plant.set_base(1900)
    [episode] = log(hass, entry).summaries()
    assert episode["cause"]["name"] == "Phon"
    assert episode["cause"]["rise"] == 1500
    assert episode["cause"]["estimated"] is True


async def test_load_turned_off_by_user_stays_in_snapshot(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    await plant.set("switch.forno", True)
    await advance(300)
    await plant.set("switch.lavatrice", True)
    await advance(3)
    await plant.set("switch.lavatrice", False)
    [episode] = log(hass, entry).summaries()
    assert episode["outcome"] == "resolved" and episode["actions"] == []
    assert episode["cause"]["name"] == "Lavatrice"
    assert len(episode["active"]) == 2


async def test_failed_shed_is_recorded(hass, plant, setup_integration, advance):
    entry = await setup_integration()

    async def broken(_call):
        raise RuntimeError("relè offline")

    hass.services.async_register("switch", "turn_off", broken)
    await plant.set("switch.forno", True)
    await plant.set("switch.lavatrice", True)
    await advance(11)
    action = log(hass, entry).summaries()[0]["actions"][0]
    assert action["type"] == "shed_failed"
    assert "relè offline" in action["error"]


async def test_no_load_available(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    await plant.set_base(4000)
    await advance(11)
    [episode] = log(hass, entry).summaries()
    assert episode["no_load_available"] is True
    assert episode["outcome"] == "open"


async def test_oscillation_is_one_episode(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    for watts in (4000, 3000, 4100, 3000):
        await plant.set_base(watts)
        await advance(5)
    assert len(log(hass, entry).summaries()) == 1
    await advance(60)
    await plant.set_base(4000)
    assert len(log(hass, entry).summaries()) == 2


async def test_sudden_power_loss_is_interrupted(
    hass, plant, setup_integration, hass_storage
):
    """Il file su disco ha un episodio aperto: HA si è spento senza chiuderlo."""
    entry = await setup_integration()
    await plant.set_base(4000)
    saved = hass_storage[LOG_STORAGE_KEY.format(entry.entry_id)]
    assert saved["data"]["episodes"][0]["outcome"] == "open"  # scritto subito

    # Si riparte dal file così com'era al momento dello spegnimento
    import copy

    crashed = copy.deepcopy(saved)
    await plant.set_base(400)
    assert await hass.config_entries.async_unload(entry.entry_id)
    hass_storage[LOG_STORAGE_KEY.format(entry.entry_id)] = crashed
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    [episode] = log(hass, entry).summaries()
    assert episode["outcome"] == "interrupted"
    assert episode["ended_at"]


async def test_regular_stop_is_not_a_blackout(hass, plant, setup_integration, hass_storage):
    entry = await setup_integration()
    await plant.set_base(4000)
    hass.bus.async_fire(EVENT_HOMEASSISTANT_STOP)
    await hass.async_block_till_done()
    saved = hass_storage[LOG_STORAGE_KEY.format(entry.entry_id)]
    assert saved["data"]["episodes"][0]["outcome"] == "stopped"


async def test_notification_contains_cause(hass, plant, setup_integration, advance):
    calls = async_mock_service(hass, "notify", "telefono")
    hass.config.language = "it"
    await setup_integration(notify_services=["notify.telefono"])
    await plant.set("switch.forno", True)
    await advance(300)
    await plant.set("switch.lavatrice", True)
    await advance(11)
    assert "Causa probabile: Lavatrice (+2000 W)." in calls[0].data["message"]


# ─── API del pannello ───────────────────────────────────────────────────────


async def test_ws_log(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    await plant.set_base(4000)
    await plant.set_base(400)
    [summary] = ws_result(hass, "log/list", entry_id=entry.entry_id)
    assert "samples" not in summary
    episode = ws_result(hass, "log/get", entry_id=entry.entry_id, episode_id=summary["id"])
    assert [0, 4000] in episode["samples"]
    with pytest.raises(Unauthorized):
        ws(hass, "log/clear", is_admin=False, entry_id=entry.entry_id)
    ws(hass, "log/clear", entry_id=entry.entry_id)
    await hass.async_block_till_done()
    assert ws_result(hass, "log/list", entry_id=entry.entry_id) == []


async def test_ws_priority_applies_without_reload(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    manager = hass.data[DOMAIN][entry.entry_id]["manager"]
    order = ["switch.lavatrice", "switch.boiler", "switch.forno"]
    ws(
        hass,
        "priority/set",
        entry_id=entry.entry_id,
        managed_entities=order,
        manual_restore_only=["switch.lavatrice"],
    )
    await hass.async_block_till_done()
    assert hass.data[DOMAIN][entry.entry_id]["manager"] is manager
    overview = ws_result(hass, "overview", entry_id=entry.entry_id)
    assert [d["entity_id"] for d in overview["managed"]] == order
    assert overview["managed"][0]["manual_only"] is True
    assert overview["managed"][0]["power_sensor"] == "sensor.lavatrice_power"
    assert overview["status_entity"] == "sensor.avoidblackout_status"

    await plant.set("switch.forno", True)
    await plant.set("switch.lavatrice", True)
    await advance(11)
    assert plant.calls == [("turn_off", "switch.lavatrice")]


async def test_ws_priority_rejects_stale_list_and_non_admin(hass, plant, setup_integration):
    entry = await setup_integration()
    stale = ws(
        hass,
        "priority/set",
        entry_id=entry.entry_id,
        managed_entities=["switch.forno"],
        manual_restore_only=[],
    )
    stale.send_error.assert_called_once()
    with pytest.raises(Unauthorized):
        ws(
            hass,
            "priority/set",
            is_admin=False,
            entry_id=entry.entry_id,
            managed_entities=list(LOADS),
            manual_restore_only=[],
        )


async def test_options_can_clear_observed(hass, plant, setup_integration):
    """Il frontend omette il campo quando l'elenco viene svuotato."""
    entry = await setup_integration(observed_entities=["switch.phon"])
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    flow = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": "general"}
    )
    await hass.config_entries.options.async_configure(
        flow["flow_id"],
        {
            "power_sensors": [METER],
            "max_threshold": 3300,
            "debounce_time": 10,
            "managed_entities": list(LOADS),
            "test_mode": False,
        },
    )
    await hass.async_block_till_done()
    assert entry.options["observed_entities"] == []


async def test_removing_entry_deletes_log(hass, plant, setup_integration, hass_storage):
    entry = await setup_integration()
    await plant.set_base(4000)
    assert LOG_STORAGE_KEY.format(entry.entry_id) in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    await hass.async_block_till_done()
    assert LOG_STORAGE_KEY.format(entry.entry_id) not in hass_storage


# ─── Storico e soglie ───────────────────────────────────────────────────────


def test_merge_readings_sums_sensors_and_keeps_extremes():
    a = [(-5, 100), (12, 3000), (14, 200)]  # picco breve dentro il secondo intervallo
    b = [(0, 50)]
    assert merge_readings([a, b], 0, 40, 10) == [[0, 150, 150], [10, 150, 3050], [20, 250, 250]]


def test_merge_readings_starts_when_data_starts():
    assert merge_readings([[(25, 400)]], 0, 40, 10) == [[20, 400, 400]]
    assert merge_readings([[]], 0, 40, 10) == []


async def test_history_without_recorder(hass, setup_integration):
    await setup_integration()
    assert (await async_get_power_history(hass, [METER]))["points"] == []


async def test_ws_limits_apply_live(hass, plant, setup_integration):
    entry = await setup_integration()
    manager = hass.data[DOMAIN][entry.entry_id]["manager"]
    ws(hass, "limits/set", entry_id=entry.entry_id, threshold=4500, debounce=20)
    await hass.async_block_till_done()
    assert hass.data[DOMAIN][entry.entry_id]["manager"] is manager
    assert hass.states.get("number.avoidblackout_max_threshold").state == "4500.0"
    assert hass.states.get("number.avoidblackout_debounce_time").state == "20.0"
    overview = ws_result(hass, "overview", entry_id=entry.entry_id)
    assert (overview["threshold"], overview["debounce"]) == (4500, 20)
    with pytest.raises(Unauthorized):
        ws(hass, "limits/set", is_admin=False, entry_id=entry.entry_id, threshold=4500, debounce=20)


async def test_ws_limits_schema_rejects_out_of_range(hass, setup_integration):
    await setup_integration()
    _, schema = hass.data["websocket_api"]["avoidblackout/limits/set"]
    base = {"id": 1, "type": "avoidblackout/limits/set", "entry_id": "x", "debounce": 20}
    schema({**base, "threshold": 3300})
    with pytest.raises(Exception, match="threshold"):
        schema({**base, "threshold": 50})


async def test_old_episodes_lose_chart_then_disappear(
    hass, plant, setup_integration, advance, monkeypatch
):
    from custom_components.avoidblackout import overload_log

    monkeypatch.setattr(overload_log, "LOG_MAX_CHARTS", 1)
    monkeypatch.setattr(overload_log, "LOG_MAX_EPISODES", 2)
    entry = await setup_integration()
    for _ in range(3):
        await plant.set_base(4000)
        await plant.set_base(400)
        await advance(40)
    newest, oldest = log(hass, entry).summaries()
    assert log(hass, entry).get(newest["id"])["samples"]
    assert log(hass, entry).get(oldest["id"])["samples"] == []
