"""Invio notifiche dirette per AvoidBlackout.

Supporta quattro canali, tutti opzionali:
- entità `notify.*` (nuovo stile, servizio `notify.send_message`)
- servizi notify legacy (es. `notify.mobile_app_iphone`, `notify.alexa_media`)
- notifica persistente nella UI di Home Assistant
- smart speaker, con frasi brevi adatte alla lettura ad alta voce

Un errore di invio non interrompe mai la logica di protezione.
"""
from __future__ import annotations

import logging
from string import Formatter
from typing import Any

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er

from .const import (
    CONF_NOTIFY_ENTITIES,
    CONF_NOTIFY_ON_RESTORE,
    CONF_NOTIFY_PERSISTENT,
    CONF_NOTIFY_SERVICES,
    CONF_SPEAKER_ENTITIES,
    CONF_SPEAKER_SERVICES,
    CONF_TTS_ENTITY,
    DEFAULT_NOTIFY_ON_RESTORE,
    DEFAULT_NOTIFY_PERSISTENT,
    DOMAIN,
    MESSAGE_PLACEHOLDERS,
    MESSAGE_PREFIX,
    SPEAKER_MESSAGE_PREFIX,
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
        "speaker_shed": "{name} spento, troppi consumi.",
        "speaker_restored": "{name} riacceso.",
        "speaker_blocked": "{name} resta spento, riaccendilo a mano.",
        "speaker_test": "Prova. ",
        "no_cause": "causa sconosciuta",
        "none": "nessuno",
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
        "speaker_shed": "{name} turned off, consumption is too high.",
        "speaker_restored": "{name} is back on.",
        "speaker_blocked": "{name} stays off, turn it on manually.",
        "speaker_test": "Test. ",
        "no_cause": "unknown cause",
        "none": "none",
        "test": " [TEST]",
    },
}


def message_is_valid(event: str, text: str) -> bool:
    """True se il testo usa solo i segnaposto ammessi, nella forma semplice {nome}."""
    try:
        fields = list(Formatter().parse(text))
    except ValueError:  # parentesi graffe non bilanciate
        return False
    return all(
        name is None or (name in MESSAGE_PLACEHOLDERS[event] and not spec and not conversion)
        for _, name, spec, conversion in fields
    )


def uses_alexa_media(hass: HomeAssistant, entity_id: str) -> bool:
    """I media_player di Alexa Media Player non supportano il TTS di Home Assistant."""
    entry = er.async_get(hass).async_get(entity_id)
    return entry is not None and entry.platform == "alexa_media"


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
        self._speakers: list[str] = list(config.get(CONF_SPEAKER_ENTITIES) or [])
        self._speaker_services: list[str] = list(config.get(CONF_SPEAKER_SERVICES) or [])
        self._tts_entity: str | None = config.get(CONF_TTS_ENTITY)
        self._custom: dict[str, str] = {
            prefix + event: (config.get(prefix + event) or "").strip()
            for prefix in (MESSAGE_PREFIX, SPEAKER_MESSAGE_PREFIX)
            for event in MESSAGE_PLACEHOLDERS
        }

    @property
    def _t(self) -> dict[str, str]:
        lang = (self.hass.config.language or "en").split("-")[0]
        return MESSAGES.get(lang, MESSAGES["en"])

    @staticmethod
    def _fmt_power(value: float | None) -> str:
        return "?" if value is None else str(int(round(value)))

    def _texts(
        self, event: str, default: str, values: dict[str, Any], test_mode: bool = False
    ) -> tuple[str, str]:
        """Testo per le notifiche e frase per gli speaker, personalizzati o predefiniti."""
        t = self._t

        def custom(prefix: str) -> str | None:
            text = self._custom[prefix + event]
            if not text:
                return None
            if not message_is_valid(event, text):
                _LOGGER.warning("Testo personalizzato non valido, uso il predefinito: %s", text)
                return None
            return text.format(**values)

        message = custom(MESSAGE_PREFIX) or default
        speech = custom(SPEAKER_MESSAGE_PREFIX) or t[f"speaker_{event}"].format(**values)
        return message, (t["speaker_test"] if test_mode else "") + speech

    def _cause_name(self, cause: dict[str, Any] | None) -> str:
        if not cause:
            return self._t["no_cause"]
        return cause["name"] or self._t["cause_unknown"]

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
                name=self._cause_name(cause),
                rise=f" (+{rise} W)" if rise is not None else "",
            )
        if manual_only:
            msg += " " + t["manual_only"]
        if len(shed_names) > 1:
            msg += " " + t["shed_list"].format(names=", ".join(shed_names))
        title = t["shed_title"] + (t["test"] if test_mode else "")
        values = {
            "name": name,
            "power": self._fmt_power(power),
            "total": self._fmt_power(total),
            "threshold": threshold,
            "cause": self._cause_name(cause),
            "shed_loads": ", ".join(shed_names) or t["none"],
        }
        await self._async_send(title, *self._texts("shed", msg, values, test_mode))

    async def async_load_restored(
        self,
        name: str,
        total: float,
        threshold: int,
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
        values = {
            "name": name,
            "total": self._fmt_power(total),
            "threshold": threshold,
            "shed_loads": ", ".join(remaining_names) or t["none"],
        }
        await self._async_send(
            title,
            *self._texts("restored", msg, values, test_mode),
            all_clear=not remaining_names,
        )

    async def async_restore_blocked(self, name: str, attempts: int) -> None:
        t = self._t
        values = {"name": name, "attempts": attempts}
        await self._async_send(
            t["blocked_title"], *self._texts("blocked", t["blocked"].format(**values), values)
        )

    async def _async_send(
        self, title: str, message: str, speech: str, all_clear: bool = False
    ) -> None:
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

        # Per ultimi: la sintesi vocale può richiedere qualche secondo
        await self._async_speak(speech)

    async def _async_speak(self, speech: str) -> None:
        """Legge la frase sugli speaker, con il metodo adatto a ciascuno."""
        notify_entities = [e for e in self._speakers if e.startswith("notify.")]
        players = [e for e in self._speakers if e.startswith("media_player.")]
        alexa = [e for e in players if uses_alexa_media(self.hass, e)]
        others = [e for e in players if e not in alexa]

        calls: list[tuple[str, str, dict[str, Any]]] = []
        if notify_entities:
            calls.append(
                ("notify", "send_message", {"entity_id": notify_entities, "message": speech})
            )
        if alexa:
            calls.append(
                (
                    "notify",
                    "alexa_media",
                    {"target": alexa, "message": speech, "data": {"type": "tts"}},
                )
            )
        if others and self._tts_entity:
            calls.append(
                (
                    "tts",
                    "speak",
                    {
                        "entity_id": self._tts_entity,
                        "media_player_entity_id": others,
                        "message": speech,
                    },
                )
            )
        for service in self._speaker_services:
            domain, _, name = service.rpartition(".")
            calls.append((domain or "notify", name, {"message": speech}))

        for domain, name, data in calls:
            try:
                await self.hass.services.async_call(domain, name, data, blocking=True)
            except Exception as err:  # noqa: BLE001 - uno speaker spento non blocca gli altri
                _LOGGER.warning("Annuncio tramite %s.%s fallito: %s", domain, name, err)
