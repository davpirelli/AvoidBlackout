"""Integrazione AvoidBlackout - PowerManager per Home Assistant."""
from __future__ import annotations

import logging
import os
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType

from . import websocket_api
from .const import (
    CONF_MANAGED_ENTITIES,
    CONF_MAX_THRESHOLD,
    CONF_OBSERVED_ENTITIES,
    CONF_POWER_SENSORS,
    CONF_TEST_MODE,
    DEVICE_NAME,
    DOMAIN,
    LOG_STORAGE_KEY,
    SERVICE_RESET_HISTORY,
    SERVICE_RESTORE_LOADS,
    SERVICE_SIMULATE_OVERLOAD,
    STORAGE_KEY,
    STORAGE_VERSION,
)
from .coordinator import PowerCoordinator
from .notifier import Notifier
from .overload_log import OverloadLog
from .power_manager import PowerManager

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.BINARY_SENSOR,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.EVENT,
]

# Integrazione configurabile solo da UI (config flow): nessuna chiave in configuration.yaml
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Chiavi che cambiano la struttura del sistema e richiedono un reload completo.
# Tutte le altre (soglia, debounce, ripristino, notifiche) sono applicate a caldo.
# Fa eccezione il semplice riordino dei dispositivi gestiti.
RELOAD_KEYS = {
    CONF_POWER_SENSORS,
    CONF_MANAGED_ENTITIES,
    CONF_OBSERVED_ENTITIES,
    CONF_TEST_MODE,
}

# Da tenere uguale alla versione nel manifest: forza il refresh della cache browser
FRONTEND_VERSION = "1.5.0-beta.1"
PANEL_URL_PATH = "avoidblackout"
PANEL_REGISTERED = f"{DOMAIN}_panel_registered"

STATIC_PATH = "/avoidblackout_static"

SERVICE_BASE_SCHEMA = vol.Schema({vol.Optional("entry_id"): cv.string})
RESTORE_LOADS_SCHEMA = SERVICE_BASE_SCHEMA.extend(
    {vol.Optional("entity_id"): cv.entity_ids}
)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Setup dell'integrazione: servizi (una sola volta) e risorse frontend."""
    _async_register_services(hass)
    websocket_api.async_register(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Setup dell'integrazione da config entry."""
    _LOGGER.info("Setup integrazione AvoidBlackout per entry %s", entry.entry_id)

    await _async_register_frontend(hass)

    config = {**entry.data, **entry.options}

    # Device virtuale creato esplicitamente: serve un device_id stabile per
    # eventi e device trigger prima che le piattaforme vengano caricate.
    device = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.entry_id)},
        name=DEVICE_NAME,
        manufacturer="AvoidBlackout",
        model="PowerManager",
    )

    coordinator = PowerCoordinator(hass, config)
    notifier = Notifier(hass, entry.entry_id, config)
    log = OverloadLog(hass, coordinator, entry.entry_id, config)
    manager = PowerManager(hass, coordinator, notifier, log, entry.entry_id, device.id, config)

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = {
        "coordinator": coordinator,
        "manager": manager,
        "notifier": notifier,
        "log": log,
        "config": config,
        "config_entities": [],  # entità number/select da risincronizzare con le options
    }

    await coordinator.async_start()
    # Prima del manager: a inizio sovraccarico i campioni devono essere già aggiornati
    await log.async_start()
    await manager.async_start()

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    _LOGGER.info(
        "Setup completato: %d sensori, %d dispositivi, soglia=%dW",
        len(config.get(CONF_POWER_SENSORS, [])),
        len(config.get(CONF_MANAGED_ENTITIES, [])),
        config.get(CONF_MAX_THRESHOLD, 0),
    )
    return True


async def _async_register_frontend(hass: HomeAssistant) -> None:
    """Serve card e pannello e li registra (una sola volta per avvio di HA)."""
    await _async_register_static(hass)
    await _async_register_panel(hass)


async def _async_register_panel(hass: HomeAssistant) -> None:
    """Aggiunge il pannello alla barra laterale."""
    if hass.data.get(PANEL_REGISTERED):
        return
    hass.data[PANEL_REGISTERED] = True

    from homeassistant.components import panel_custom

    await panel_custom.async_register_panel(
        hass,
        frontend_url_path=PANEL_URL_PATH,
        webcomponent_name="avoidblackout-panel",
        sidebar_title="AvoidBlackout",
        sidebar_icon="mdi:home-lightning-bolt",
        module_url=f"{STATIC_PATH}/avoidblackout-panel.js?v={FRONTEND_VERSION}",
    )


async def _async_register_static(hass: HomeAssistant) -> None:
    """Serve i file JS e registra la card nelle dashboard."""
    if hass.data.get(f"{DOMAIN}_frontend_registered"):
        return
    hass.data[f"{DOMAIN}_frontend_registered"] = True

    from homeassistant.components.frontend import add_extra_js_url
    from homeassistant.components.http import StaticPathConfig

    local_path = os.path.join(os.path.dirname(__file__), "www")
    await hass.http.async_register_static_paths(
        [StaticPathConfig(STATIC_PATH, local_path, True)]
    )

    card_url = f"{STATIC_PATH}/avoidblackout-card.js?v={FRONTEND_VERSION}"
    add_extra_js_url(hass, card_url)

    # Registrata anche come Lovelace resource: viene caricata in modo bloccante
    # prima del primo render della dashboard (evita "Custom element doesn't exist").
    await _async_register_lovelace_resource(hass, card_url)


async def _async_register_lovelace_resource(hass: HomeAssistant, url: str) -> None:
    """Registra il JS della card come Lovelace dashboard resource (modalità storage)."""
    try:
        lovelace_data = hass.data.get("lovelace")
        if lovelace_data is None:
            _LOGGER.debug("Lovelace non ancora pronto, skip registrazione resource")
            return

        resources = getattr(lovelace_data, "resources", None)
        if resources is None and isinstance(lovelace_data, dict):
            resources = lovelace_data.get("resources")
        if resources is None:
            return

        if hasattr(resources, "async_load") and not getattr(resources, "loaded", True):
            await resources.async_load()

        base_url = url.split("?")[0]
        existing = next(
            (
                item
                for item in resources.async_items()
                if item.get("url", "").split("?")[0] == base_url
            ),
            None,
        )

        if existing:
            if existing.get("url") != url:
                await resources.async_update_item(existing["id"], {"url": url, "res_type": "js"})
                _LOGGER.info("Lovelace resource aggiornata: %s", url)
        else:
            await resources.async_create_item({"url": url, "res_type": "js"})
            _LOGGER.info("Lovelace resource creata: %s", url)

    except Exception as err:  # noqa: BLE001
        # Dashboard in modalità YAML: resta il fallback di add_extra_js_url
        _LOGGER.warning("Impossibile registrare Lovelace resource (%s): %s", url, err)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload dell'integrazione."""
    data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if not data:
        return True

    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False

    await data["manager"].async_stop()
    await data["log"].async_stop()
    await data["coordinator"].async_stop()
    hass.data[DOMAIN].pop(entry.entry_id)
    return True


async def async_remove_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Config entry rimossa: elimina i dati su disco e, se era l'ultima, il pannello."""
    await Store(hass, STORAGE_VERSION, STORAGE_KEY.format(entry.entry_id)).async_remove()
    await Store(hass, STORAGE_VERSION, LOG_STORAGE_KEY.format(entry.entry_id)).async_remove()

    others = [e for e in hass.config_entries.async_entries(DOMAIN) if e.entry_id != entry.entry_id]
    if not others and hass.data.pop(PANEL_REGISTERED, False):
        from homeassistant.components.frontend import async_remove_panel

        async_remove_panel(hass, PANEL_URL_PATH)


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Applica le modifiche a options/data.

    Reload completo solo per sensori, dispositivi gestiti e modalità test;
    tutto il resto viene applicato a caldo e propagato alle entità di configurazione.
    """
    data = hass.data.get(DOMAIN, {}).get(entry.entry_id)
    if not data:
        await hass.config_entries.async_reload(entry.entry_id)
        return

    new_config = {**entry.data, **entry.options}
    old_config = data["config"]
    changed = {
        key
        for key in set(new_config) | set(old_config)
        if new_config.get(key) != old_config.get(key)
    }
    if not changed:
        return

    reload_keys = changed & RELOAD_KEYS
    if set(new_config[CONF_MANAGED_ENTITIES]) == set(old_config[CONF_MANAGED_ENTITIES]):
        reload_keys.discard(CONF_MANAGED_ENTITIES)  # solo riordino: applicabile a caldo
    if reload_keys:
        _LOGGER.info("Reload completo richiesto per %s", reload_keys)
        await hass.config_entries.async_reload(entry.entry_id)
        return

    _LOGGER.info("Configurazione aggiornata a caldo: %s", sorted(changed))
    data["config"] = new_config
    data["coordinator"].update_threshold(int(new_config[CONF_MAX_THRESHOLD]))
    data["manager"].apply_config(new_config)
    data["notifier"].apply_config(new_config)
    for entity in data["config_entities"]:
        entity.async_refresh_from_config(new_config)


def _managers_for_call(hass: HomeAssistant, call: ServiceCall) -> list[PowerManager]:
    """Manager a cui applicare un servizio: entry indicata o tutte le entry."""
    entries: dict[str, dict[str, Any]] = hass.data.get(DOMAIN, {})
    entry_id = call.data.get("entry_id")
    if entry_id:
        if entry_id not in entries:
            _LOGGER.error("Config entry %s non trovata", entry_id)
            return []
        return [entries[entry_id]["manager"]]
    return [data["manager"] for data in entries.values()]


def _async_register_services(hass: HomeAssistant) -> None:
    """Registra i servizi dell'integrazione."""

    async def handle_simulate_overload(call: ServiceCall) -> None:
        for manager in _managers_for_call(hass, call):
            await manager.simulate_overload()

    async def handle_reset_history(call: ServiceCall) -> None:
        for manager in _managers_for_call(hass, call):
            manager.reset_shutdown_history()

    async def handle_restore_loads(call: ServiceCall) -> None:
        entity_ids = call.data.get("entity_id")
        for manager in _managers_for_call(hass, call):
            await manager.async_restore_loads(entity_ids)

    hass.services.async_register(
        DOMAIN, SERVICE_SIMULATE_OVERLOAD, handle_simulate_overload, SERVICE_BASE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_RESET_HISTORY, handle_reset_history, SERVICE_BASE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_RESTORE_LOADS, handle_restore_loads, RESTORE_LOADS_SCHEMA
    )
