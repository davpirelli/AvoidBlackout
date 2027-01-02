"""Test di smart speaker e testi personalizzati."""
from __future__ import annotations

import pytest

from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import async_mock_service

from custom_components.avoidblackout.notifier import message_is_valid


async def overload(plant, advance):
    """La lavatrice fa superare la soglia, viene spento il forno."""
    await plant.set("switch.forno", True)
    await advance(300)
    await plant.set("switch.lavatrice", True)
    await advance(11)


async def open_step(hass, entry, step):
    flow = await hass.config_entries.options.async_init(entry.entry_id)
    return await hass.config_entries.options.async_configure(
        flow["flow_id"], {"next_step_id": step}
    )


@pytest.mark.parametrize(
    ("event", "text", "valid"),
    [
        ("shed", "{name} spento per colpa di {cause}", True),
        ("shed", "testo senza segnaposto", True),
        ("shed", "", True),
        ("shed", "{nome} spento", False),
        ("shed", "{name", False),
        ("shed", "{name.__class__}", False),
        ("shed", "{name!r}", False),
        ("shed", "{}", False),
        ("restored", "{cause}", False),
        ("blocked", "{name}: {attempts}", True),
    ],
)
def test_message_validation(event, text, valid):
    assert message_is_valid(event, text) is valid


async def test_each_speaker_uses_its_method(hass, plant, setup_integration, advance):
    hass.config.language = "it"
    er.async_get(hass).async_get_or_create(
        "media_player", "alexa_media", "x", suggested_object_id="echo"
    )
    tts = async_mock_service(hass, "tts", "speak")
    alexa = async_mock_service(hass, "notify", "alexa_media")
    send = async_mock_service(hass, "notify", "send_message")
    legacy = async_mock_service(hass, "notify", "speaker_vecchio")
    phone = async_mock_service(hass, "notify", "telefono")
    await setup_integration(
        speaker_entities=["media_player.nest", "media_player.echo", "notify.echo_speak"],
        speaker_services=["notify.speaker_vecchio"],
        tts_entity="tts.voce",
        notify_services=["notify.telefono"],
    )
    await overload(plant, advance)

    speech = "Forno spento, troppi consumi."
    assert tts[0].data == {
        "entity_id": "tts.voce",
        "media_player_entity_id": ["media_player.nest"],
        "message": speech,
    }
    assert alexa[0].data["target"] == ["media_player.echo"]
    assert send[0].data == {"entity_id": ["notify.echo_speak"], "message": speech}
    assert legacy[0].data == {"message": speech}
    assert "Causa probabile" in phone[0].data["message"]


async def test_failing_speaker_does_not_stop_the_others(hass, plant, setup_integration, advance):
    async def broken(_call):
        raise RuntimeError("speaker offline")

    hass.services.async_register("notify", "send_message", broken)
    legacy = async_mock_service(hass, "notify", "altro")
    await setup_integration(
        speaker_entities=["notify.rotto"], speaker_services=["notify.altro"]
    )
    await overload(plant, advance)
    assert len(legacy) == 1
    assert plant.on["switch.forno"] is False


async def test_custom_texts(hass, plant, setup_integration, advance):
    speaker = async_mock_service(hass, "notify", "speaker")
    phone = async_mock_service(hass, "notify", "telefono")
    await setup_integration(
        speaker_services=["notify.speaker"],
        notify_services=["notify.telefono"],
        speaker_message_shed="Ho spento {name} per colpa di {cause}",
        message_shed="{name} {power}/{total}/{threshold} [{shed_loads}]",
        speaker_message_restored="{name} ok, restano {shed_loads}",
    )
    await overload(plant, advance)
    assert speaker[0].data["message"] == "Ho spento Forno per colpa di Lavatrice"
    assert phone[0].data["message"] == "Forno 1800/4200/3300 [Forno]"

    await plant.set("switch.lavatrice", False)
    await advance(90)  # ripristino intelligente
    assert speaker[1].data["message"] == "Forno ok, restano none"


async def test_invalid_stored_text_falls_back(hass, plant, setup_integration, advance):
    speaker = async_mock_service(hass, "notify", "speaker")
    await setup_integration(
        speaker_services=["notify.speaker"], speaker_message_shed="{sbagliato}"
    )
    await overload(plant, advance)
    assert speaker[0].data["message"] == "Forno turned off, consumption is too high."


async def test_speakers_step_requires_tts_and_applies_live(hass, plant, setup_integration):
    entry = await setup_integration()
    flow = await open_step(hass, entry, "speakers")
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"speaker_entities": ["media_player.nest"]}
    )
    assert result["errors"] == {"tts_entity": "tts_required"}
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"speaker_entities": ["media_player.nest"], "tts_entity": "tts.voce"}
    )
    await hass.async_block_till_done()
    assert entry.options["speaker_entities"] == ["media_player.nest"]

    # I campi svuotati nel frontend non vengono inviati
    flow = await open_step(hass, entry, "speakers")
    await hass.config_entries.options.async_configure(flow["flow_id"], {})
    assert entry.options["speaker_entities"] == [] and entry.options["tts_entity"] is None


async def test_messages_step_rejects_bad_placeholder(hass, plant, setup_integration):
    entry = await setup_integration()
    flow = await open_step(hass, entry, "messages")
    assert "`{cause}`" in flow["description_placeholders"]["shed_fields"]
    result = await hass.config_entries.options.async_configure(
        flow["flow_id"], {"speaker_message_shed": "{nome} spento", "message_shed": "{name}"}
    )
    assert result["errors"] == {"speaker_message_shed": "invalid_placeholder"}
    await hass.config_entries.options.async_configure(
        flow["flow_id"], {"speaker_message_shed": "{name} spento"}
    )
    assert entry.options["speaker_message_shed"] == "{name} spento"
    assert entry.options["message_shed"] == ""
