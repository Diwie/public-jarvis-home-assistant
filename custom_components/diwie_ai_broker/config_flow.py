"""Browser setup for local Jarvis functions and the optional AI broker."""
from uuid import UUID
import ipaddress
import asyncio
import re

import aiohttp
import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers import selector

from .api import SUPPORTED_CAPABILITIES, fetch_identity_info, validate_endpoint, validate_credentials
from .settings import load as load_settings, save as save_settings

DOMAIN = "diwie_ai_broker"
ENTITY_RE = re.compile(r"^[a-z][a-z0-9_]*\.[a-z0-9_]+$")
CALENDAR_GROUPS = (
    "family", "school", "choir", "birthday", "holiday", "vacation", "waste", "extra",
)
TEMPERATURE_LABELS = {
    "kitchen": "In der Küche",
    "living": "Im Wohnzimmer",
    "outside": "Draußen",
    "garden": "Im Gartenhaus",
}


def _entry_title(capabilities):
    if tuple(capabilities) == ("jarvis-ai",):
        return "Diwie AI Broker Jarvis"
    return "Diwie AI Broker"


def _clean_entity(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("Expected entity ID")
    value = value.strip()
    if not value:
        return ""
    if not ENTITY_RE.fullmatch(value):
        raise ValueError("Invalid entity ID")
    return value


def _clean_entities(value):
    if value is None:
        return []
    if isinstance(value, str):
        value = [value]
    if not isinstance(value, list):
        raise ValueError("Expected entity list")
    entities = []
    for item in value:
        entity = _clean_entity(item)
        if entity and entity not in entities:
            entities.append(entity)
    return entities


def _as_list(value):
    return value if isinstance(value, list) else []


def _settings_schema(settings):
    calendar = settings.get("calendar", {}) if isinstance(settings.get("calendar"), dict) else {}
    kiosk = settings.get("kiosk", {}) if isinstance(settings.get("kiosk"), dict) else {}
    temperatures = kiosk.get("temperatures", {}) if isinstance(kiosk.get("temperatures"), dict) else {}
    music = settings.get("music", {}) if isinstance(settings.get("music"), dict) else {}
    radio = settings.get("radio", {}) if isinstance(settings.get("radio"), dict) else {}

    fields = {
        vol.Optional(
            "weather_entity",
            description={"suggested_value": settings.get("weather_entity") or None},
        ): selector.EntitySelector(selector.EntitySelectorConfig(domain="weather")),
        vol.Optional(
            "shopping_todo_entity",
            description={"suggested_value": settings.get("shopping_todo_entity") or None},
        ): selector.EntitySelector(selector.EntitySelectorConfig(domain="todo")),
    }
    for group in CALENDAR_GROUPS:
        fields[vol.Optional(
            f"calendar_{group}",
            description={"suggested_value": list(_as_list(calendar.get(group, [])))},
        )] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain="calendar", multiple=True)
        )
    for key in TEMPERATURE_LABELS:
        item = temperatures.get(key) if isinstance(temperatures.get(key), dict) else {}
        fields[vol.Optional(
            f"kiosk_{key}_entity",
            description={"suggested_value": item.get("entity") or None},
        )] = selector.EntitySelector(
            selector.EntitySelectorConfig(domain="sensor")
        )
    fuel = kiosk.get("fuel_stations", [])
    fuel_entities = [
        item.get("entity") for item in fuel
        if isinstance(item, dict) and isinstance(item.get("entity"), str)
    ] if isinstance(fuel, list) else []
    fields[vol.Optional(
        "kiosk_fuel_stations",
        description={"suggested_value": fuel_entities},
    )] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor", multiple=True)
    )
    fields[vol.Optional(
        "kiosk_warning_entities",
        description={"suggested_value": list(_as_list(kiosk.get("warning_entities", [])))},
    )] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="binary_sensor", multiple=True)
    )
    fields[vol.Optional(
        "kiosk_vacuum_name",
        default=str(kiosk.get("vacuum_name") or "Staubsauger"),
    )] = str
    fields[vol.Optional(
        "kiosk_vacuum_status_entity",
        description={"suggested_value": kiosk.get("vacuum_status_entity") or None},
    )] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="sensor")
    )
    fields[vol.Optional(
        "kiosk_vacuum_water_entity",
        description={"suggested_value": kiosk.get("vacuum_water_entity") or None},
    )] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="binary_sensor")
    )
    fields[vol.Optional(
        "kiosk_fridge_entity",
        description={"suggested_value": kiosk.get("fridge_entity") or None},
    )] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="binary_sensor")
    )
    fields[vol.Optional(
        "music_media_player",
        description={"suggested_value": music.get("media_player") or None},
    )] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="media_player")
    )
    fields[vol.Optional(
        "music_playlists_script",
        description={"suggested_value": music.get("playlists_script") or None},
    )] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="script")
    )
    fields[vol.Optional(
        "radio_media_player",
        description={"suggested_value": radio.get("media_player") or None},
    )] = selector.EntitySelector(
        selector.EntitySelectorConfig(domain="media_player")
    )
    fields[vol.Optional(
        "radio_name",
        default=str(radio.get("radio_name") or "Alexa"),
    )] = str
    return vol.Schema(fields)


def _apply_schema(hass, user_input, current):
    updated = {
        "weather_entity": _clean_entity(user_input.get("weather_entity")),
        "shopping_todo_entity": _clean_entity(user_input.get("shopping_todo_entity")),
        "calendar": {},
        "kiosk": {},
        "music": {},
        "radio": {},
    }
    for group in CALENDAR_GROUPS:
        updated["calendar"][group] = _clean_entities(user_input.get(f"calendar_{group}"))

    old_kiosk = current.get("kiosk", {}) if isinstance(current.get("kiosk"), dict) else {}
    old_temperatures = old_kiosk.get("temperatures", {})
    if not isinstance(old_temperatures, dict):
        old_temperatures = {}
    temperatures = {}
    for key, label in TEMPERATURE_LABELS.items():
        entity = _clean_entity(user_input.get(f"kiosk_{key}_entity"))
        if entity:
            old_item = old_temperatures.get(key, {})
            old_label = old_item.get("label") if isinstance(old_item, dict) else None
            temperatures[key] = {
                "label": old_label if isinstance(old_label, str) and old_label else label,
                "entity": entity,
            }
    fuel_old = old_kiosk.get("fuel_stations", [])
    fuel_labels = {
        item.get("entity"): item.get("label")
        for item in fuel_old
        if isinstance(item, dict) and isinstance(item.get("entity"), str)
    } if isinstance(fuel_old, list) else {}
    fuel_stations = []
    for index, entity in enumerate(_clean_entities(user_input.get("kiosk_fuel_stations")), start=1):
        label = fuel_labels.get(entity)
        if not isinstance(label, str) or not label.strip():
            state = hass.states.get(entity)
            label = (state.attributes.get("friendly_name") if state else None) or f"Tankstelle {index}"
        fuel_stations.append({"label": label, "entity": entity})
    vacuum_name = str(user_input.get("kiosk_vacuum_name") or "").strip() or "Staubsauger"
    updated["kiosk"] = {
        "temperatures": temperatures,
        "fuel_stations": fuel_stations,
        "warning_entities": _clean_entities(user_input.get("kiosk_warning_entities")),
        "vacuum_name": vacuum_name,
        "vacuum_status_entity": _clean_entity(user_input.get("kiosk_vacuum_status_entity")),
        "vacuum_water_entity": _clean_entity(user_input.get("kiosk_vacuum_water_entity")),
        "fridge_entity": _clean_entity(user_input.get("kiosk_fridge_entity")),
    }
    updated["music"] = {
        "media_player": _clean_entity(user_input.get("music_media_player")),
        "playlists_script": _clean_entity(user_input.get("music_playlists_script")),
    }
    updated["radio"] = {
        "media_player": _clean_entity(user_input.get("radio_media_player")),
        "radio_name": str(user_input.get("radio_name") or "").strip() or "Alexa",
    }
    return updated


class DiwieBrokerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo):
        props = discovery_info.properties
        try:
            identity = UUID(props.get("id", ""))
            address = ipaddress.IPv4Address(discovery_info.host)
            host = discovery_info.hostname.rstrip(".").lower()
            announced = {c for c in str(props.get("capabilities", "")).split(",") if c}
            if (not identity.int or not address.is_private or address.is_loopback
                or address.is_link_local or address.is_unspecified
                or not host.endswith(".local")
                or not 1024 <= discovery_info.port <= 65535
                or props.get("version") != "1"
                or not announced.intersection(SUPPORTED_CAPABILITIES)):
                raise ValueError("Unsupported discovery")
        except (ValueError, TypeError, AttributeError):
            return self.async_abort(reason="invalid_discovery")
        await self.async_set_unique_id(str(identity))
        self._abort_if_unique_id_configured()
        self.context["title_placeholders"] = {"name": _entry_title(sorted(
            announced.intersection(SUPPORTED_CAPABILITIES)))}
        self._candidate = {"host": host, "port": discovery_info.port, "instance_id": str(identity)}
        return await self.async_step_confirm()

    async def async_step_user(self, user_input=None):
        return self.async_show_menu(
            step_id="user",
            menu_options=["local", "broker"],
        )

    async def async_step_local(self, user_input=None):
        await self.async_set_unique_id("jarvis_local")
        self._abort_if_unique_id_configured()
        current = load_settings(self.hass)
        errors = {}
        if user_input is not None:
            try:
                updated = {
                    "weather_entity": _clean_entity(user_input.get("weather_entity")),
                    "shopping_todo_entity": _clean_entity(user_input.get("shopping_todo_entity")),
                }
                merged = {**current, **updated}
                await self.hass.async_add_executor_job(save_settings, self.hass, merged)
                return self.async_create_entry(title="Jarvis", data={"kind": "local"})
            except (OSError, ValueError):
                errors["base"] = "invalid_input"
        schema = vol.Schema({
            vol.Optional(
                "weather_entity",
                description={"suggested_value": current.get("weather_entity") or None},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="weather")),
            vol.Optional(
                "shopping_todo_entity",
                description={"suggested_value": current.get("shopping_todo_entity") or None},
            ): selector.EntitySelector(selector.EntitySelectorConfig(domain="todo")),
        })
        return self.async_show_form(step_id="local", data_schema=schema, errors=errors)

    async def _pair(self, step, user_input):
        errors = {}
        candidate = getattr(self, "_candidate", {})
        if user_input is not None:
            try:
                host, port = validate_endpoint(user_input["host"], user_input["port"])
                token, fingerprint = validate_credentials(user_input["token"], user_input["fingerprint"])
                actual, capabilities = await fetch_identity_info(
                    async_get_clientsession(self.hass), host, port, token, fingerprint)
                if candidate.get("instance_id") and actual != candidate["instance_id"]:
                    errors["base"] = "identity_mismatch"
                else:
                    await self.async_set_unique_id(actual)
                    self._abort_if_unique_id_configured()
                    return self.async_create_entry(title=_entry_title(capabilities), data={
                        "host": host, "port": port, "instance_id": actual,
                        "token": token, "fingerprint": fingerprint,
                        "capabilities": list(capabilities),
                    })
            except PermissionError:
                errors["base"] = "invalid_auth"
            except aiohttp.ServerFingerprintMismatch:
                errors["base"] = "certificate_mismatch"
            except (aiohttp.ClientError, TimeoutError, OSError):
                errors["base"] = "cannot_connect"
            except (ValueError, KeyError, TypeError):
                errors["base"] = "invalid_input"
        schema = vol.Schema({
            vol.Required("host", default=candidate.get("host", "")): str,
            vol.Required("port", default=candidate.get("port", 18766)): vol.All(vol.Coerce(int), vol.Range(min=1024, max=65535)),
            vol.Required("token"): selector.TextSelector(selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)),
            vol.Required("fingerprint"): str,
        })
        return self.async_show_form(step_id=step, data_schema=schema, errors=errors)

    async def async_step_confirm(self, user_input=None):
        return await self._pair("confirm", user_input)

    async def async_step_broker(self, user_input=None):
        return await self._pair("broker", user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return JarvisOptionsFlow(config_entry)


class JarvisOptionsFlow(config_entries.OptionsFlow):
    """Edit all household entity assignments in the browser."""

    def __init__(self, config_entry):
        self._entry = config_entry

    async def async_step_init(self, user_input=None):
        current = load_settings(self.hass)
        errors = {}
        if user_input is not None:
            try:
                updated = _apply_schema(self.hass, user_input, current)
                await self.hass.async_add_executor_job(save_settings, self.hass, updated)
                self.hass.config_entries.async_schedule_reload(self._entry.entry_id)
                return self.async_create_entry(title="", data={})
            except (OSError, ValueError):
                errors["base"] = "invalid_input"
                current = load_settings(self.hass)
        return self.async_show_form(
            step_id="init",
            data_schema=_settings_schema(current),
            errors=errors,
        )
