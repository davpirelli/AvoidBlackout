"""Descrizioni leggibili degli eventi di AvoidBlackout nel logbook (Attività).

Senza questa piattaforma il logbook mostra solo "Carico sganciato" (lo stato
dell'event entity); qui ogni evento diventa una frase completa, collegata al
carico interessato così compare anche nel logbook del singolo dispositivo.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Any

from homeassistant.components.logbook import (
    LOGBOOK_ENTRY_ENTITY_ID,
    LOGBOOK_ENTRY_ICON,
    LOGBOOK_ENTRY_MESSAGE,
    LOGBOOK_ENTRY_NAME,
)
from homeassistant.core import Event, HomeAssistant, callback

from .const import (
    DOMAIN,
    EVENT_LOAD_RESTORED,
    EVENT_LOAD_SHED,
    EVENT_OVERLOAD_ENDED,
    EVENT_OVERLOAD_STARTED,
    EVENT_RESTORE_BLOCKED,
)

LOGBOOK_NAME = "AvoidBlackout"

MESSAGES = {
    "it": {
        # Voci collegate al carico: HA usa il nome del carico come soggetto
        # (es. "Forno — sganciato da AvoidBlackout (1800 W): ...").
        "shed": "sganciato da AvoidBlackout ({power} W): consumo {total} W, soglia {threshold} W",
        "restored_automatic": "riacceso automaticamente da AvoidBlackout",
        "restored_manual": "riacceso da AvoidBlackout su richiesta",
        "restored_external": "riacceso manualmente, rimosso dai carichi sganciati",
        "still_shed": " · ancora sganciati: {names}",
        "all_restored": " · tutti i carichi ripristinati",
        "blocked": "ripristino automatico sospeso dopo {attempts} tentativi falliti",
        "manual_only": " · solo ripristino manuale",
        # Voci non collegate a un carico: soggetto "AvoidBlackout"
        "overload_started": "ha rilevato un sovraccarico: {total} W oltre la soglia di {threshold} W",
        "overload_ended": "sovraccarico terminato: consumo {total} W",
        "overload_ended_shed": "sovraccarico terminato: consumo {total} W · sganciati: {names}",
        "test": " [TEST]",
    },
    "en": {
        "shed": "shed by AvoidBlackout ({power} W): consumption {total} W, threshold {threshold} W",
        "restored_automatic": "automatically turned back on by AvoidBlackout",
        "restored_manual": "turned back on by AvoidBlackout on request",
        "restored_external": "turned back on manually, removed from shed loads",
        "still_shed": " · still off: {names}",
        "all_restored": " · all loads restored",
        "blocked": "automatic restore suspended after {attempts} failed attempts",
        "manual_only": " · manual restore only",
        "overload_started": "detected an overload: {total} W over the {threshold} W threshold",
        "overload_ended": "overload ended: consumption {total} W",
        "overload_ended_shed": "overload ended: consumption {total} W · shed: {names}",
        "test": " [TEST]",
    },
}


def _w(value: Any) -> str:
    try:
        return str(int(round(float(value))))
    except (TypeError, ValueError):
        return "?"


@callback
def async_describe_events(
    hass: HomeAssistant,
    async_describe_event: Callable[[str, str, Callable[[Event], dict[str, str]]], None],
) -> None:
    """Registra le descrizioni per gli eventi avoidblackout_*."""

    def _t() -> dict[str, str]:
        lang = (hass.config.language or "en").split("-")[0]
        return MESSAGES.get(lang, MESSAGES["en"])

    def _entry(data: dict[str, Any], message: str, icon: str) -> dict[str, str]:
        if data.get("test_mode"):
            message += _t()["test"]
        entry = {
            LOGBOOK_ENTRY_NAME: LOGBOOK_NAME,
            LOGBOOK_ENTRY_MESSAGE: message,
            LOGBOOK_ENTRY_ICON: icon,
        }
        if data.get("entity_id"):
            entry[LOGBOOK_ENTRY_ENTITY_ID] = data["entity_id"]
        return entry

    @callback
    def describe_shed(event: Event) -> dict[str, str]:
        data = event.data
        message = _t()["shed"].format(
            name=data.get("name") or data.get("entity_id"),
            power=_w(data.get("power")),
            total=_w(data.get("total_before", data.get("total_power"))),
            threshold=_w(data.get("threshold")),
        )
        if data.get("manual_only"):
            message += _t()["manual_only"]
        return _entry(data, message, "mdi:power-plug-off")

    @callback
    def describe_restored(event: Event) -> dict[str, str]:
        data = event.data
        t = _t()
        source = data.get("source", "automatic")
        message = t.get(f"restored_{source}", t["restored_automatic"]).format(
            name=data.get("name") or data.get("entity_id")
        )
        remaining = data.get("shed_loads") or []
        message += (
            t["still_shed"].format(names=", ".join(remaining)) if remaining else t["all_restored"]
        )
        return _entry(data, message, "mdi:power-plug")

    @callback
    def describe_overload_started(event: Event) -> dict[str, str]:
        data = event.data
        message = _t()["overload_started"].format(
            total=_w(data.get("total_power")), threshold=_w(data.get("threshold"))
        )
        return _entry(data, message, "mdi:flash-alert")

    @callback
    def describe_overload_ended(event: Event) -> dict[str, str]:
        data = event.data
        t = _t()
        shed = data.get("shed_loads") or []
        key = "overload_ended_shed" if shed else "overload_ended"
        message = t[key].format(total=_w(data.get("total_power")), names=", ".join(shed))
        return _entry(data, message, "mdi:shield-check")

    @callback
    def describe_blocked(event: Event) -> dict[str, str]:
        data = event.data
        message = _t()["blocked"].format(
            name=data.get("name") or data.get("entity_id"), attempts=data.get("attempts", "?")
        )
        return _entry(data, message, "mdi:restore-alert")

    async_describe_event(DOMAIN, EVENT_LOAD_SHED, describe_shed)
    async_describe_event(DOMAIN, EVENT_LOAD_RESTORED, describe_restored)
    async_describe_event(DOMAIN, EVENT_OVERLOAD_STARTED, describe_overload_started)
    async_describe_event(DOMAIN, EVENT_OVERLOAD_ENDED, describe_overload_ended)
    async_describe_event(DOMAIN, EVENT_RESTORE_BLOCKED, describe_blocked)
