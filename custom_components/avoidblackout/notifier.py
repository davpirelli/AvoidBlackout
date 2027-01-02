"""Invio notifiche dirette per AvoidBlackout.

Supporta tre canali, tutti opzionali:
- entità `notify.*` (nuovo stile, servizio `notify.send_message`)
- servizi notify legacy (es. `notify.mobile_app_iphone`, `notify.alexa_media`)
- notifica persistente nella UI di Home Assistant

Un errore di invio non interrompe mai la logica di protezione.
"""
from __future__ import annotations

import logging
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant

from .const import (
    CONF_NOTIFY_ENTITIES,
    CONF_NOTIFY_ON_RESTORE,
    CONF_NOTIFY_PERSISTENT,
    CONF_NOTIFY_SERVICES,
    DEFAULT_NOTIFY_ON_RESTORE,
    DEFAULT_NOTIFY_PERSISTENT,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

MESSAGES = {
    "it": {
        "shed_title": "⚡ AvoidBlackout: carico sganciato",
        "shed": "Sganciato {name} ({power} W). Consumo {total} W, soglia {threshold} W.",
        "shed_list": "Carichi sganciati: {names}.",
        "cause": "Causa probabile: {name}{rise}.",
        "cause_unknown": "un dispositivo non monitorato",
        "manual_only": "Non verrà riacceso automaticamente.",
        "restored_title": "🔌 AvoidBlackout: carico ripristinato",
        "restored_auto": "Riacceso automaticamente {name}. Consumo ora {total} W.",
        "restored_manual": "Riacceso {name}. Consumo ora {total} W.",
        "still_shed": "Ancora sganciati: {names}.",
        "all_restored": "Tutti i carichi sono stati ripristinati.",
        "blocked_title": "⚠️ AvoidBlackout: ripristino sospeso",
        "blocked": (
            "Il ripristino automatico di {name} è sospeso dopo {attempts} tentativi "
            "falliti (il consumo torna sopra soglia). Riaccendilo manualmente quando "
            "c'è margine."
        ),
        "test": " [TEST]",
    },
    "en": {
        "shed_title": "⚡ AvoidBlackout: load shed",
        "shed": "Turned off {name} ({power} W). Consumption {total} W, threshold {threshold} W.",
        "shed_list": "Shed loads: {names}.",
        "cause": "Probable cause: {name}{rise}.",
        "cause_unknown": "an unmonitored device",
        "manual_only": "It will not be turned back on automatically.",
        "restored_title": "🔌 AvoidBlackout: load restored",
        "restored_auto": "Automatically turned {name} back on. Consumption now {total} W.",
        "restored_manual": "Turned {name} back on. Consumption now {total} W.",
        "still_shed": "Still off: {names}.",
        "all_restored": "All loads have been restored.",
        "blocked_title": "⚠️ AvoidBlackout: restore suspended",
        "blocked": (
            "Automatic restore of {name} is suspended after {attempts} failed attempts "
            "(consumption goes back over the threshold). Turn it on manually when "
            "there is headroom."
        ),
        "test": " [TEST]",
    },
}


class Notifier:
    """Gestisce l'invio delle notifiche dirette."""

    def __init__(self, hass: HomeAssistant, entry_id: str, config: dict[str, Any]) -> None:
        self.hass = hass
        self._notification_id = f"{DOMAIN}_{entry_id}"
        self.apply_config(config)

    def apply_config(self, config: dict[str, Any]) -> None:
        """Applica (anche a caldo) la configurazione delle notifiche."""
        self._entities: list[str] = list(config.get(CONF_NOTIFY_ENTITIES) or [])
        self._services: list[str] = list(config.get(CONF_NOTIFY_SERVICES) or [])
        self._persistent: bool = config.get(CONF_NOTIFY_PERSISTENT, DEFAULT_NOTIFY_PERSISTENT)
        self._on_restore: bool = config.get(CONF_NOTIFY_ON_RESTORE, DEFAULT_NOTIFY_ON_RESTORE)

    @property
    def _t(self) -> dict[str, str]:
        lang = (self.hass.config.language or "en").split("-")[0]
        return MESSAGES.get(lang, MESSAGES["en"])

    @staticmethod
    def _fmt_power(value: float | None) -> str:
        return "?" if value is None else str(int(round(value)))

    async def async_load_shed(
        self,
        name: str,
        power: float | None,
        total: float,
        threshold: int,
        shed_names: list[str],
        test_mode: bool,
        manual_only: bool = False,
        cause: dict[str, Any] | None = None,
    ) -> None:
        t = self._t
        msg = t["shed"].format(
            name=name,
            power=self._fmt_power(power),
            total=self._fmt_power(total),
            threshold=threshold,
        )
        if cause:
            rise = cause["rise"]
            msg += " " + t["cause"].format(
                name=cause["name"] or t["cause_unknown"],
                rise=f" (+{rise} W)" if rise is not None else "",
            )
        if manual_only:
            msg += " " + t["manual_only"]
        if len(shed_names) > 1:
            msg += " " + t["shed_list"].format(names=", ".join(shed_names))
        title = t["shed_title"] + (t["test"] if test_mode else "")
        await self._async_send(title, msg)

    async def async_load_restored(
        self,
        name: str,
        total: float,
        remaining_names: list[str],
        automatic: bool,
        test_mode: bool,
    ) -> None:
        if not self._on_restore:
            return
        t = self._t
        key = "restored_auto" if automatic else "restored_manual"
        msg = t[key].format(name=name, total=self._fmt_power(total))
        if remaining_names:
            msg += " " + t["still_shed"].format(names=", ".join(remaining_names))
        else:
            msg += " " + t["all_restored"]
        title = t["restored_title"] + (t["test"] if test_mode else "")
        await self._async_send(title, msg, all_clear=not remaining_names)

    async def async_restore_blocked(self, name: str, attempts: int) -> None:
        t = self._t
        await self._async_send(
            t["blocked_title"], t["blocked"].format(name=name, attempts=attempts)
        )

    async def _async_send(self, title: str, message: str, all_clear: bool = False) -> None:
        """Invia il messaggio su tutti i canali configurati."""
        if self._entities:
            try:
                await self.hass.services.async_call(
                    "notify",
                    "send_message",
                    {"entity_id": self._entities, "title": title, "message": message},
                    blocking=True,
                )
            except Exception as err:  # noqa: BLE001 - mai bloccare la protezione
                _LOGGER.warning("Invio notifica a %s fallito: %s", self._entities, err)

        for service in self._services:
            domain, _, name = service.partition(".")
            if not name:
                domain, name = "notify", service
            try:
                await self.hass.services.async_call(
                    domain,
                    name,
                    {"title": title, "message": message},
                    blocking=True,
                )
            except Exception as err:  # noqa: BLE001
                _LOGGER.warning("Invio notifica tramite %s fallito: %s", service, err)

        if self._persistent:
            # Un'unica notifica persistente per entry, aggiornata a ogni evento.
            # Quando tutti i carichi sono ripristinati viene rimossa.
            if all_clear:
                persistent_notification.async_dismiss(self.hass, self._notification_id)
            else:
                persistent_notification.async_create(
                    self.hass, message, title=title, notification_id=self._notification_id
                )
