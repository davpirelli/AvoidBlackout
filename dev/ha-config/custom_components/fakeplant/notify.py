"""notify.telefono_finto: entità notify che mostra i messaggi come notifica persistente."""
import logging

from homeassistant.components import persistent_notification
from homeassistant.components.notify import NotifyEntity

from . import DOMAIN, device_info

_LOGGER = logging.getLogger(__name__)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([FakePhone()])


class FakePhone(NotifyEntity):
    _attr_has_entity_name = True
    _attr_name = None
    _attr_unique_id = f"{DOMAIN}_phone_notify"
    _attr_device_info = device_info("phone", "Telefono finto")

    async def async_send_message(self, message: str, title: str | None = None) -> None:
        _LOGGER.info("NOTIFICA [%s] %s", title, message)
        self.hass.bus.async_fire("fakeplant_notified", {"title": title, "message": message})
        persistent_notification.async_create(
            self.hass, message, title=f"📱 {title or 'Notifica'}"
        )
