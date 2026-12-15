"""Test del ripristino automatico e dello storico dei carichi sganciati."""
from __future__ import annotations

from homeassistant.core import HomeAssistant

from custom_components.avoidblackout.const import (
    CONF_RESTORE_MODE,
    DOMAIN,
    RESTORE_MODE_OFF,
    RESTORE_MODE_TIMED,
)


def manager(hass: HomeAssistant, entry):
    return hass.data[DOMAIN][entry.entry_id]["manager"]


def shed_ids(hass: HomeAssistant, entry) -> list[str]:
    return [load.entity_id for load in manager(hass, entry).shed_loads]


def status_attrs(hass: HomeAssistant) -> dict:
    return hass.states.get("sensor.avoidblackout_status").attributes


async def set_threshold(hass: HomeAssistant, value: int) -> None:
    """Cambia la soglia dalla number entity (applicata a caldo)."""
    entity_id = next(
        s.entity_id
        for s in hass.states.async_all("number")
        if s.entity_id.endswith("max_threshold")
    )
    await hass.services.async_call(
        "number", "set_value", {"entity_id": entity_id, "value": value}, blocking=True
    )
    await hass.async_block_till_done()


async def overload_forno_lavatrice(plant):
    """400 + 1800 + 2000 = 4200 W > 3300 W."""
    plant.on["switch.forno"] = True
    plant.on["switch.lavatrice"] = True
    plant.publish()
    await plant.hass.async_block_till_done()


async def test_sheds_multiple_loads_until_under_threshold(hass, plant, setup_integration, advance):
    entry = await setup_integration(max_threshold=1000)
    await overload_forno_lavatrice(plant)  # 4200 W
    await advance(11)
    assert shed_ids(hass, entry) == ["switch.forno"]  # 2400 W, ancora sopra
    await advance(11)
    assert shed_ids(hass, entry) == ["switch.forno", "switch.lavatrice"]  # 400 W
    assert status_attrs(hass)["shutdown_entities"] == ["switch.forno", "switch.lavatrice"]
    assert [l["power"] for l in status_attrs(hass)["shed_loads"]] == [1800, 2000]


async def test_smart_restore_waits_for_headroom(hass, plant, setup_integration, advance):
    entry = await setup_integration()
    await overload_forno_lavatrice(plant)
    await advance(11)
    assert shed_ids(hass, entry) == ["switch.forno"]

    # 2400 + 1800 + 200 > 3300: nessun margine
    await advance(120)
    assert not plant.on["switch.forno"]
    restore = status_attrs(hass)["restore"]
    assert restore["waiting_for_headroom"] is True
    assert restore["needed_power"] == 2000

    # Margine: 1300 + 2000 = 3300 <= 3300, ma deve durare 20 s
    await plant.set("switch.lavatrice", False)
    await plant.set_base(1300)
    await advance(10)
    assert not plant.on["switch.forno"]
    await advance(15)
    assert plant.on["switch.forno"]
    assert shed_ids(hass, entry) == []


async def test_smart_restore_respects_min_off_time(hass, plant, setup_integration, advance):
    entry = await setup_integration(min_off_time=120)
    await overload_forno_lavatrice(plant)
    await advance(11)
    await plant.set("switch.lavatrice", False)  # 400 W: margine abbondante
    await advance(60)
    assert not plant.on["switch.forno"]
    await advance(90)
    assert plant.on["switch.forno"]


async def test_restore_lifo_order(hass, plant, setup_integration, advance):
    entry = await setup_integration(max_threshold=1000)
    await overload_forno_lavatrice(plant)
    await advance(22)
    assert shed_ids(hass, entry) == ["switch.forno", "switch.lavatrice"]

    # Alziamo la soglia: c'è spazio per entrambi, ripristinati uno alla volta
    await set_threshold(hass, 5000)
    # lavatrice: sganciata a t=22, tempo minimo 30 s + 20 s di margine stabile
    await advance(60)
    # Il primo a tornare è l'ultimo sganciato (lavatrice)
    assert plant.on["switch.lavatrice"]
    assert not plant.on["switch.forno"]
    # forno: almeno 30 s dopo il ripristino precedente + 20 s di margine stabile
    await advance(60)
    assert plant.on["switch.forno"]


async def test_timed_restore(hass, plant, setup_integration, advance):
    entry = await setup_integration(restore_mode=RESTORE_MODE_TIMED, min_off_time=0)
    await overload_forno_lavatrice(plant)
    await advance(11)
    assert shed_ids(hass, entry) == ["switch.forno"]
    await advance(50)
    assert not plant.on["switch.forno"]  # restore_delay = 1 minuto
    await advance(15)
    assert plant.on["switch.forno"]


async def test_restore_off_keeps_loads_off(hass, plant, setup_integration, advance):
    entry = await setup_integration(restore_mode=RESTORE_MODE_OFF)
    await overload_forno_lavatrice(plant)
    await advance(11)
    await plant.set("switch.lavatrice", False)
    await advance(600, step=30)
    assert not plant.on["switch.forno"]
    assert shed_ids(hass, entry) == ["switch.forno"]


async def test_flapping_backoff_and_block(hass, plant, setup_integration, advance):
    """Un carico che appena riacceso causa di nuovo sovraccarico viene bloccato."""
    entry = await setup_integration(restore_max_attempts=2)

    async def cycle():
        # sovraccarico → sgancio del forno
        await advance(11)
        assert not plant.on["switch.forno"]

    await overload_forno_lavatrice(plant)
    await cycle()
    # Margine fittizio: base scende, il forno viene riacceso...
    await plant.set_base(0)
    plant.power["switch.lavatrice"] = 1000
    plant.publish()
    await hass.async_block_till_done()  # 1000 + 1800 + 200 = 3000 <= 3300
    await advance(60)
    assert plant.on["switch.forno"]
    # ...ma subito dopo il consumo risale
    await plant.set_base(1000)  # 1000 + 1000 + 1800 = 3800
    await cycle()
    load = manager(hass, entry).shed_loads[0]
    assert load.attempts == 1
    assert not load.blocked
    assert load.not_before is not None

    # Backoff: 30 s + 300 s prima di riprovare anche se c'è margine
    await plant.set_base(0)
    await advance(200, step=10)
    assert not plant.on["switch.forno"]
    await advance(200, step=10)
    assert plant.on["switch.forno"]

    # Secondo fallimento → bloccato
    await plant.set_base(1000)
    await cycle()
    load = manager(hass, entry).shed_loads[0]
    assert load.attempts == 2
    assert load.blocked
    assert status_attrs(hass)["shed_loads"][0]["blocked"] is True

    await plant.set_base(0)
    await advance(1800, step=60)
    assert not plant.on["switch.forno"], "il ripristino automatico è sospeso"


async def test_external_turn_on_removes_from_list(hass, plant, setup_integration, advance):
    entry = await setup_integration(restore_mode=RESTORE_MODE_OFF)
    await overload_forno_lavatrice(plant)
    await advance(11)
    await plant.set("switch.lavatrice", False)
    assert shed_ids(hass, entry) == ["switch.forno"]

    await plant.set("switch.forno", True)  # l'utente lo riaccende
    assert shed_ids(hass, entry) == []
    assert status_attrs(hass)["shutdown_entities"] == []


async def test_restore_loads_service(hass, plant, setup_integration, advance):
    entry = await setup_integration(restore_mode=RESTORE_MODE_OFF, max_threshold=1000)
    await overload_forno_lavatrice(plant)
    await advance(22)
    assert shed_ids(hass, entry) == ["switch.forno", "switch.lavatrice"]

    await hass.services.async_call(
        DOMAIN, "restore_loads", {"entity_id": "switch.forno"}, blocking=True
    )
    assert plant.on["switch.forno"]
    assert shed_ids(hass, entry) == ["switch.lavatrice"]

    await hass.services.async_call(DOMAIN, "restore_loads", {}, blocking=True)
    assert plant.on["switch.lavatrice"]
    assert shed_ids(hass, entry) == []


async def test_reset_history_does_not_turn_on(hass, plant, setup_integration, advance):
    entry = await setup_integration(restore_mode=RESTORE_MODE_OFF)
    await overload_forno_lavatrice(plant)
    await advance(11)
    await hass.services.async_call(DOMAIN, "reset_history", {}, blocking=True)
    assert shed_ids(hass, entry) == []
    assert not plant.on["switch.forno"]


async def test_shed_list_survives_reload(hass, plant, setup_integration, advance):
    entry = await setup_integration(restore_mode=RESTORE_MODE_OFF)
    await overload_forno_lavatrice(plant)
    await advance(11)
    assert shed_ids(hass, entry) == ["switch.forno"]

    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert shed_ids(hass, entry) == ["switch.forno"]
    assert status_attrs(hass)["shutdown_entities"] == ["switch.forno"]


async def test_manual_only_load_is_never_auto_restored(hass, plant, setup_integration, advance):
    """Un carico "solo manuale" resta spento; gli altri vengono ripristinati."""
    entry = await setup_integration(
        max_threshold=1000, manual_restore_only=["switch.forno"], min_off_time=0
    )
    await overload_forno_lavatrice(plant)
    await advance(22)
    assert shed_ids(hass, entry) == ["switch.forno", "switch.lavatrice"]

    status = status_attrs(hass)
    assert status["restore"]["next_entity"] == "switch.lavatrice"
    assert status["restore"]["manual_only"] == ["Forno"]
    assert [l["manual_only"] for l in status["shed_loads"]] == [True, False]

    # C'è margine per tutto: torna solo la lavatrice
    await set_threshold(hass, 9000)
    await advance(600, step=10)
    assert plant.on["switch.lavatrice"]
    assert not plant.on["switch.forno"]
    assert shed_ids(hass, entry) == ["switch.forno"]
    restore = status_attrs(hass)["restore"]
    assert "next_entity" not in restore
    assert restore["manual_only"] == ["Forno"]

    # Ripristino manuale con il servizio: funziona
    await hass.services.async_call(
        DOMAIN, "restore_loads", {"entity_id": "switch.forno"}, blocking=True
    )
    assert plant.on["switch.forno"]
    assert shed_ids(hass, entry) == []


async def test_restore_options_apply_live(hass, plant, setup_integration):
    """I parametri di ripristino cambiati dalle opzioni non richiedono un reload."""
    entry = await setup_integration()
    mgr = manager(hass, entry)
    hass.config_entries.async_update_entry(
        entry,
        options={CONF_RESTORE_MODE: RESTORE_MODE_TIMED, "manual_restore_only": ["switch.boiler"]},
    )
    await hass.async_block_till_done()
    assert manager(hass, entry) is mgr  # nessun reload
    assert mgr.restore_mode == RESTORE_MODE_TIMED
    assert mgr.is_manual_only("switch.boiler")
    assert status_attrs(hass)["restore"]["mode"] == RESTORE_MODE_TIMED


async def test_existing_entries_keep_restore_off(hass, plant, advance):
    """Le entry create prima del ripristino automatico non lo attivano da sole."""
    from pytest_homeassistant_custom_component.common import MockConfigEntry

    from .conftest import LOADS, METER

    entry = MockConfigEntry(
        domain=DOMAIN,
        data={
            "test_mode": False,
            "power_sensors": [METER],
            "max_threshold": 3300,
            "debounce_time": 10,
            "managed_entities": list(LOADS),
        },
    )
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert manager(hass, entry).restore_mode == RESTORE_MODE_OFF

    await overload_forno_lavatrice(plant)
    await advance(11)
    await plant.set("switch.lavatrice", False)
    await advance(600, step=30)
    assert not plant.on["switch.forno"]
