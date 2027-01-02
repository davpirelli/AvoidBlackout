"""Config flow per AvoidBlackout - PowerManager."""
from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import selector

from .const import (
    CONF_DEBOUNCE_TIME,
    CONF_MANAGED_ENTITIES,
    CONF_MANUAL_RESTORE_ONLY,
    CONF_MAX_THRESHOLD,
    CONF_MIN_OFF_TIME,
    CONF_NOTIFY_ENTITIES,
    CONF_NOTIFY_ON_RESTORE,
    CONF_NOTIFY_PERSISTENT,
    CONF_NOTIFY_SERVICES,
    CONF_OBSERVED_ENTITIES,
    CONF_POWER_SENSORS,
    CONF_RESTORE_DELAY,
    CONF_RESTORE_MARGIN,
    CONF_RESTORE_MAX_ATTEMPTS,
    CONF_RESTORE_MODE,
    CONF_RESTORE_STABLE_TIME,
    CONF_TEST_MODE,
    DEBOUNCE_STEP,
    DEFAULT_DEBOUNCE,
    DEFAULT_MIN_OFF_TIME,
    DEFAULT_NOTIFY_ON_RESTORE,
    DEFAULT_NOTIFY_PERSISTENT,
    DEFAULT_RESTORE_DELAY,
    DEFAULT_RESTORE_MARGIN,
    DEFAULT_RESTORE_MAX_ATTEMPTS,
    DEFAULT_RESTORE_MODE,
    DEFAULT_RESTORE_MODE_LEGACY,
    DEFAULT_RESTORE_STABLE_TIME,
    DEFAULT_TEST_MODE,
    DEFAULT_THRESHOLD,
    DOMAIN,
    ERROR_DEBOUNCE_INVALID,
    ERROR_INVALID_POWER_SENSORS,
    ERROR_NO_DEVICES_SELECTED,
    ERROR_THRESHOLD_INVALID,
    MANAGED_DOMAINS,
    MAX_DEBOUNCE,
    MAX_THRESHOLD,
    MIN_DEBOUNCE,
    MIN_THRESHOLD,
    OBSERVED_DOMAINS,
    POWER_UNIT_OF_MEASUREMENT,
    RESTORE_MODES,
    THRESHOLD_STEP,
)

_LOGGER = logging.getLogger(__name__)


# ─── Schemi riutilizzati da config flow e options flow ──────────────────────


def _number(min_v: int, max_v: int, step: int, unit: str) -> selector.NumberSelector:
    return selector.NumberSelector(
        selector.NumberSelectorConfig(
            min=min_v,
            max=max_v,
            step=step,
            unit_of_measurement=unit,
            mode=selector.NumberSelectorMode.BOX,
        )
    )


def _sensors_selector() -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor", multiple=True)
    )


def _devices_selector() -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain=MANAGED_DOMAINS, multiple=True)
    )


def _observed_field(cfg: dict[str, Any]) -> dict[vol.Optional, selector.EntitySelector]:
    """Campo "dispositivi da osservare".

    Usa suggested_value e non default: con default non si potrebbe svuotare l'elenco.
    """
    return {
        vol.Optional(
            CONF_OBSERVED_ENTITIES,
            description={"suggested_value": list(cfg.get(CONF_OBSERVED_ENTITIES) or [])},
        ): selector.EntitySelector(
            selector.EntitySelectorConfig(
                filter=[
                    {"domain": "sensor", "device_class": "power"},
                    {"domain": OBSERVED_DOMAINS},
                ],
                multiple=True,
            )
        )
    }


def _restore_schema(
    hass: HomeAssistant, cfg: dict[str, Any], default_mode: str
) -> vol.Schema:
    managed: list[str] = list(cfg.get(CONF_MANAGED_ENTITIES) or [])
    manual_default = [e for e in cfg.get(CONF_MANUAL_RESTORE_ONLY) or [] if e in managed]
    manual_options = []
    for entity_id in managed:
        state = hass.states.get(entity_id)
        manual_options.append(
            selector.SelectOptionDict(
                value=entity_id, label=state.name if state else entity_id
            )
        )
    return vol.Schema(
        {
            vol.Required(
                CONF_RESTORE_MODE, default=cfg.get(CONF_RESTORE_MODE, default_mode)
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=RESTORE_MODES,
                    translation_key=CONF_RESTORE_MODE,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
            vol.Required(
                CONF_MIN_OFF_TIME, default=cfg.get(CONF_MIN_OFF_TIME, DEFAULT_MIN_OFF_TIME)
            ): _number(0, 3600, 1, "s"),
            vol.Required(
                CONF_RESTORE_DELAY, default=cfg.get(CONF_RESTORE_DELAY, DEFAULT_RESTORE_DELAY)
            ): _number(1, 240, 1, "min"),
            vol.Required(
                CONF_RESTORE_MARGIN,
                default=cfg.get(CONF_RESTORE_MARGIN, DEFAULT_RESTORE_MARGIN),
            ): _number(0, 3000, 1, "W"),
            vol.Required(
                CONF_RESTORE_STABLE_TIME,
                default=cfg.get(CONF_RESTORE_STABLE_TIME, DEFAULT_RESTORE_STABLE_TIME),
            ): _number(10, 1800, 1, "s"),
            vol.Required(
                CONF_RESTORE_MAX_ATTEMPTS,
                default=cfg.get(CONF_RESTORE_MAX_ATTEMPTS, DEFAULT_RESTORE_MAX_ATTEMPTS),
            ): _number(1, 10, 1, ""),
            # Checkbox per ogni dispositivo gestito: mai riacceso automaticamente
            vol.Optional(
                CONF_MANUAL_RESTORE_ONLY, default=manual_default
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=manual_options,
                    multiple=True,
                    mode=selector.SelectSelectorMode.LIST,
                )
            ),
        }
    )


def _legacy_notify_services(hass: HomeAssistant) -> list[str]:
    """Servizi notify legacy disponibili (es. notify.mobile_app_iphone)."""
    services = hass.services.async_services_for_domain("notify")
    return sorted(
        f"notify.{name}"
        for name in services
        if name not in ("send_message", "persistent_notification")
    )


def _notify_schema(hass: HomeAssistant, cfg: dict[str, Any]) -> vol.Schema:
    current_services = list(cfg.get(CONF_NOTIFY_SERVICES) or [])
    service_options = sorted(set(_legacy_notify_services(hass)) | set(current_services))
    return vol.Schema(
        {
            vol.Optional(
                CONF_NOTIFY_ENTITIES, default=list(cfg.get(CONF_NOTIFY_ENTITIES) or [])
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="notify", multiple=True)
            ),
            vol.Optional(CONF_NOTIFY_SERVICES, default=current_services): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=service_options,
                    multiple=True,
                    custom_value=True,
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_NOTIFY_PERSISTENT,
                default=cfg.get(CONF_NOTIFY_PERSISTENT, DEFAULT_NOTIFY_PERSISTENT),
            ): selector.BooleanSelector(),
            vol.Required(
                CONF_NOTIFY_ON_RESTORE,
                default=cfg.get(CONF_NOTIFY_ON_RESTORE, DEFAULT_NOTIFY_ON_RESTORE),
            ): selector.BooleanSelector(),
        }
    )


def _clean_restore_input(user_input: dict[str, Any]) -> dict[str, Any]:
    """I NumberSelector restituiscono float: normalizza a int."""
    return {
        key: (int(value) if isinstance(value, float) else value)
        for key, value in user_input.items()
    }


def _validate_power_sensors(hass: HomeAssistant, sensors: list[str]) -> str | None:
    """Ritorna la chiave d'errore oppure None se i sensori sono validi."""
    if not sensors:
        return ERROR_INVALID_POWER_SENSORS
    for entity_id in sensors:
        state = hass.states.get(entity_id)
        if state is None:
            # Sensore non ancora inizializzato: non blocchiamo
            continue
        unit = state.attributes.get("unit_of_measurement")
        if unit != POWER_UNIT_OF_MEASUREMENT:
            _LOGGER.warning("Sensore %s ha unità '%s' invece di 'W'", entity_id, unit)
            return ERROR_INVALID_POWER_SENSORS
    return None


def _validate_threshold_debounce(threshold: float, debounce: float) -> str | None:
    if not MIN_THRESHOLD <= threshold <= MAX_THRESHOLD:
        return ERROR_THRESHOLD_INVALID
    if not MIN_DEBOUNCE <= debounce <= MAX_DEBOUNCE:
        return ERROR_DEBOUNCE_INVALID
    return None


# ─── Config flow ─────────────────────────────────────────────────────────────


class AvoidBlackoutConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Config flow: test mode → sensori → soglia → dispositivi → ripristino → notifiche."""

    VERSION = 1

    def __init__(self) -> None:
        self._config_data: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config_data[CONF_TEST_MODE] = user_input.get(CONF_TEST_MODE, DEFAULT_TEST_MODE)
            return await self.async_step_sensors()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_TEST_MODE, default=DEFAULT_TEST_MODE): selector.BooleanSelector(),
                }
            ),
        )

    async def async_step_sensors(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            sensors = user_input.get(CONF_POWER_SENSORS, [])
            error = _validate_power_sensors(self.hass, sensors)
            if error is None:
                self._config_data[CONF_POWER_SENSORS] = sensors
                return await self.async_step_threshold()
            errors["base"] = error

        return self.async_show_form(
            step_id="sensors",
            data_schema=vol.Schema({vol.Required(CONF_POWER_SENSORS): _sensors_selector()}),
            errors=errors,
        )

    async def async_step_threshold(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            threshold = user_input.get(CONF_MAX_THRESHOLD, DEFAULT_THRESHOLD)
            debounce = user_input.get(CONF_DEBOUNCE_TIME, DEFAULT_DEBOUNCE)
            error = _validate_threshold_debounce(threshold, debounce)
            if error is None:
                self._config_data[CONF_MAX_THRESHOLD] = int(threshold)
                self._config_data[CONF_DEBOUNCE_TIME] = int(debounce)
                return await self.async_step_devices()
            errors["base"] = error

        return self.async_show_form(
            step_id="threshold",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MAX_THRESHOLD, default=DEFAULT_THRESHOLD): _number(
                        MIN_THRESHOLD, MAX_THRESHOLD, THRESHOLD_STEP, "W"
                    ),
                    vol.Required(CONF_DEBOUNCE_TIME, default=DEFAULT_DEBOUNCE): _number(
                        MIN_DEBOUNCE, MAX_DEBOUNCE, DEBOUNCE_STEP, "s"
                    ),
                }
            ),
            errors=errors,
        )

    async def async_step_devices(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        if user_input is not None:
            devices = user_input.get(CONF_MANAGED_ENTITIES, [])
            if devices:
                self._config_data[CONF_MANAGED_ENTITIES] = devices
                self._config_data[CONF_OBSERVED_ENTITIES] = user_input.get(
                    CONF_OBSERVED_ENTITIES, []
                )
                return await self.async_step_restore()
            errors["base"] = ERROR_NO_DEVICES_SELECTED

        return self.async_show_form(
            step_id="devices",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_MANAGED_ENTITIES): _devices_selector(),
                    **_observed_field(user_input or {}),
                }
            ),
            errors=errors,
        )

    async def async_step_restore(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config_data.update(_clean_restore_input(user_input))
            return await self.async_step_notifications()

        return self.async_show_form(
            step_id="restore",
            data_schema=_restore_schema(self.hass, self._config_data, DEFAULT_RESTORE_MODE),
        )

    async def async_step_notifications(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config_data.update(user_input)
            return await self.async_step_confirm()

        return self.async_show_form(
            step_id="notifications",
            data_schema=_notify_schema(self.hass, self._config_data),
        )

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self.async_create_entry(
                title="AvoidBlackout PowerManager", data=self._config_data
            )

        cfg = self._config_data
        notify_count = len(cfg.get(CONF_NOTIFY_ENTITIES) or []) + len(
            cfg.get(CONF_NOTIFY_SERVICES) or []
        )
        return self.async_show_form(
            step_id="confirm",
            data_schema=vol.Schema({}),
            description_placeholders={
                "sensors_count": str(len(cfg.get(CONF_POWER_SENSORS, []))),
                "threshold": str(cfg.get(CONF_MAX_THRESHOLD, 0)),
                "debounce": str(cfg.get(CONF_DEBOUNCE_TIME, 0)),
                "devices_count": str(len(cfg.get(CONF_MANAGED_ENTITIES, []))),
                "restore_mode": str(cfg.get(CONF_RESTORE_MODE, DEFAULT_RESTORE_MODE)),
                "notify_count": str(notify_count),
                "test_mode": "✔" if cfg.get(CONF_TEST_MODE) else "✘",
            },
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry):
        return AvoidBlackoutOptionsFlow()


# ─── Options flow ────────────────────────────────────────────────────────────


class AvoidBlackoutOptionsFlow(config_entries.OptionsFlow):
    """Options flow a menu: generale, ripristino, notifiche, riordino priorità."""

    @property
    def _current(self) -> dict[str, Any]:
        return {**self.config_entry.data, **self.config_entry.options}

    def _save(self, changes: dict[str, Any]):
        return self.async_create_entry(data={**self.config_entry.options, **changes})

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        return self.async_show_menu(
            step_id="init",
            menu_options=["general", "restore", "notifications", "reorder"],
        )

    async def async_step_general(self, user_input: dict[str, Any] | None = None):
        errors: dict[str, str] = {}
        cfg = self._current

        if user_input is not None:
            error = _validate_power_sensors(self.hass, user_input.get(CONF_POWER_SENSORS, []))
            if error is None:
                error = _validate_threshold_debounce(
                    user_input[CONF_MAX_THRESHOLD], user_input[CONF_DEBOUNCE_TIME]
                )
            if error is None and not user_input.get(CONF_MANAGED_ENTITIES):
                error = ERROR_NO_DEVICES_SELECTED
            if error is None:
                user_input.setdefault(CONF_OBSERVED_ENTITIES, [])
                user_input[CONF_MAX_THRESHOLD] = int(user_input[CONF_MAX_THRESHOLD])
                user_input[CONF_DEBOUNCE_TIME] = int(user_input[CONF_DEBOUNCE_TIME])
                return self._save(user_input)
            errors["base"] = error
            cfg = {**cfg, **user_input}

        schema = vol.Schema(
            {
                vol.Required(CONF_POWER_SENSORS, default=cfg.get(CONF_POWER_SENSORS, [])): _sensors_selector(),
                vol.Required(
                    CONF_MAX_THRESHOLD, default=cfg.get(CONF_MAX_THRESHOLD, DEFAULT_THRESHOLD)
                ): _number(MIN_THRESHOLD, MAX_THRESHOLD, THRESHOLD_STEP, "W"),
                vol.Required(
                    CONF_DEBOUNCE_TIME, default=cfg.get(CONF_DEBOUNCE_TIME, DEFAULT_DEBOUNCE)
                ): _number(MIN_DEBOUNCE, MAX_DEBOUNCE, DEBOUNCE_STEP, "s"),
                vol.Required(
                    CONF_MANAGED_ENTITIES, default=cfg.get(CONF_MANAGED_ENTITIES, [])
                ): _devices_selector(),
                **_observed_field(cfg),
                vol.Optional(
                    CONF_TEST_MODE, default=cfg.get(CONF_TEST_MODE, DEFAULT_TEST_MODE)
                ): selector.BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="general", data_schema=schema, errors=errors)

    async def async_step_restore(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self._save(_clean_restore_input(user_input))
        return self.async_show_form(
            step_id="restore",
            data_schema=_restore_schema(self.hass, self._current, DEFAULT_RESTORE_MODE_LEGACY),
        )

    async def async_step_notifications(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            return self._save(user_input)
        return self.async_show_form(
            step_id="notifications",
            data_schema=_notify_schema(self.hass, self._current),
        )

    async def async_step_reorder(self, user_input: dict[str, Any] | None = None):
        """Riordino della priorità tramite slot pos_0, pos_1, ..."""
        errors: dict[str, str] = {}
        current_devices: list[str] = list(self._current.get(CONF_MANAGED_ENTITIES, []))

        if user_input is not None:
            new_order = [user_input[f"pos_{i}"] for i in range(len(current_devices))]
            if len(set(new_order)) != len(new_order):
                errors["base"] = "duplicate_device"
            elif set(new_order) != set(current_devices):
                errors["base"] = "missing_devices"
            else:
                return self._save({CONF_MANAGED_ENTITIES: new_order})

        options = []
        for entity_id in current_devices:
            state = self.hass.states.get(entity_id)
            name = state.name if state else entity_id
            options.append(selector.SelectOptionDict(label=f"{name} ({entity_id})", value=entity_id))

        schema = vol.Schema(
            {
                vol.Required(f"pos_{i}", default=entity_id): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=options, mode=selector.SelectSelectorMode.DROPDOWN
                    )
                )
                for i, entity_id in enumerate(current_devices)
            }
        )
        return self.async_show_form(
            step_id="reorder",
            data_schema=schema,
            errors=errors,
            description_placeholders={"count": str(len(current_devices))},
        )
