"""API websocket usata dal pannello di AvoidBlackout."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_DEBOUNCE_TIME,
    CONF_MANAGED_ENTITIES,
    CONF_MANUAL_RESTORE_ONLY,
    CONF_MAX_THRESHOLD,
    CONF_OBSERVED_ENTITIES,
    CONF_POWER_SENSORS,
    DEFAULT_DEBOUNCE,
    DOMAIN,
    MAX_DEBOUNCE,
    MAX_THRESHOLD,
    MIN_DEBOUNCE,
    MIN_THRESHOLD,
)
from .power_history import async_get_power_history
from .power_sensors import find_power_sensor


@callback
def async_register(hass: HomeAssistant) -> None:
    """Registra i comandi (una sola volta per avvio di HA)."""
    for command in (
        ws_instances,
        ws_overview,
        ws_log_list,
        ws_log_get,
        ws_log_clear,
        ws_set_priority,
        ws_history,
        ws_set_limits,
    ):
        websocket_api.async_register_command(hass, command)


def _get_entry(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> tuple[ConfigEntry, dict[str, Any]] | None:
    """Config entry richiesta e relativi oggetti; risponde con errore se non è caricata."""
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    data = hass.data.get(DOMAIN, {}).get(msg["entry_id"])
    if entry is None or data is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Entry not loaded")
        return None
    return entry, data


@callback
@websocket_api.websocket_command({vol.Required("type"): "avoidblackout/instances"})
def ws_instances(hass, connection, msg) -> None:
    """Istanze caricate."""
    connection.send_result(
        msg["id"],
        [
            {"entry_id": entry.entry_id, "title": entry.title}
            for entry in hass.config_entries.async_entries(DOMAIN)
            if entry.entry_id in hass.data.get(DOMAIN, {})
        ],
    )


@callback
@websocket_api.websocket_command(
    {vol.Required("type"): "avoidblackout/overview", vol.Required("entry_id"): str}
)
def ws_overview(hass, connection, msg) -> None:
    """Configurazione mostrata dal pannello. I consumi live li legge il frontend."""
    if (found := _get_entry(hass, connection, msg)) is None:
        return
    entry, _ = found
    config = {**entry.data, **entry.options}
    manual_only = config.get(CONF_MANUAL_RESTORE_ONLY) or []

    def device(entity_id: str) -> dict[str, Any]:
        state = hass.states.get(entity_id)
        return {
            "entity_id": entity_id,
            "name": state.name if state else entity_id,
            "power_sensor": find_power_sensor(hass, entity_id),
            "manual_only": entity_id in manual_only,
        }

    connection.send_result(
        msg["id"],
        {
            "status_entity": er.async_get(hass).async_get_entity_id(
                "sensor", DOMAIN, f"{entry.entry_id}_avoidblackout_status"
            ),
            "threshold": config[CONF_MAX_THRESHOLD],
            "debounce": config.get(CONF_DEBOUNCE_TIME, DEFAULT_DEBOUNCE),
            "limits": {
                "threshold": [MIN_THRESHOLD, MAX_THRESHOLD],
                "debounce": [MIN_DEBOUNCE, MAX_DEBOUNCE],
            },
            "managed": [device(e) for e in config[CONF_MANAGED_ENTITIES]],
            "observed": [device(e) for e in config.get(CONF_OBSERVED_ENTITIES) or []],
        },
    )


@callback
@websocket_api.websocket_command(
    {vol.Required("type"): "avoidblackout/log/list", vol.Required("entry_id"): str}
)
def ws_log_list(hass, connection, msg) -> None:
    """Episodi dal più recente, senza grafico."""
    if (found := _get_entry(hass, connection, msg)) is not None:
        connection.send_result(msg["id"], found[1]["log"].summaries())


@callback
@websocket_api.websocket_command(
    {
        vol.Required("type"): "avoidblackout/log/get",
        vol.Required("entry_id"): str,
        vol.Required("episode_id"): str,
    }
)
def ws_log_get(hass, connection, msg) -> None:
    """Episodio completo, con i campioni di potenza."""
    if (found := _get_entry(hass, connection, msg)) is None:
        return
    episode = found[1]["log"].get(msg["episode_id"])
    if episode is None:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Episode not found")
        return
    connection.send_result(msg["id"], episode)


@websocket_api.require_admin
@websocket_api.websocket_command(
    {vol.Required("type"): "avoidblackout/log/clear", vol.Required("entry_id"): str}
)
@websocket_api.async_response
async def ws_log_clear(hass, connection, msg) -> None:
    """Svuota il registro."""
    if (found := _get_entry(hass, connection, msg)) is not None:
        await found[1]["log"].async_clear()
        connection.send_result(msg["id"])


@callback
@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "avoidblackout/priority/set",
        vol.Required("entry_id"): str,
        vol.Required("managed_entities"): cv.entity_ids,
        vol.Required("manual_restore_only"): cv.entity_ids,
    }
)
def ws_set_priority(hass, connection, msg) -> None:
    """Salva ordine di sgancio e carichi "solo manuale".

    Accetta solo un riordino: se nel frattempo l'elenco dei dispositivi è cambiato
    altrove, salvare quello vecchio lo sovrascriverebbe.
    """
    if (found := _get_entry(hass, connection, msg)) is None:
        return
    entry, _ = found
    current = {**entry.data, **entry.options}[CONF_MANAGED_ENTITIES]
    order = msg["managed_entities"]
    if sorted(order) != sorted(current) or not set(msg["manual_restore_only"]) <= set(order):
        connection.send_error(
            msg["id"], websocket_api.ERR_INVALID_FORMAT, "Managed devices have changed"
        )
        return
    hass.config_entries.async_update_entry(
        entry,
        options={
            **entry.options,
            CONF_MANAGED_ENTITIES: order,
            CONF_MANUAL_RESTORE_ONLY: msg["manual_restore_only"],
        },
    )
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): "avoidblackout/history", vol.Required("entry_id"): str}
)
@websocket_api.async_response
async def ws_history(hass, connection, msg) -> None:
    """Consumo totale delle ultime 24 ore."""
    if (found := _get_entry(hass, connection, msg)) is None:
        return
    entry, _ = found
    sensors = {**entry.data, **entry.options}[CONF_POWER_SENSORS]
    connection.send_result(msg["id"], await async_get_power_history(hass, sensors))


@callback
@websocket_api.require_admin
@websocket_api.websocket_command(
    {
        vol.Required("type"): "avoidblackout/limits/set",
        vol.Required("entry_id"): str,
        vol.Required("threshold"): vol.All(int, vol.Range(min=MIN_THRESHOLD, max=MAX_THRESHOLD)),
        vol.Required("debounce"): vol.All(int, vol.Range(min=MIN_DEBOUNCE, max=MAX_DEBOUNCE)),
    }
)
def ws_set_limits(hass, connection, msg) -> None:
    """Salva soglia e debounce, applicati a caldo."""
    if (found := _get_entry(hass, connection, msg)) is None:
        return
    entry, _ = found
    hass.config_entries.async_update_entry(
        entry,
        options={
            **entry.options,
            CONF_MAX_THRESHOLD: msg["threshold"],
            CONF_DEBOUNCE_TIME: msg["debounce"],
        },
    )
    connection.send_result(msg["id"])
