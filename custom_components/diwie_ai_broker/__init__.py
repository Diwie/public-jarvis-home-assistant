"""Local Diwie AI Broker integration and Jarvis assistant functions."""
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from .api import SUPPORTED_CAPABILITIES
from .coordinator import BrokerCoordinator, JarvisStatusCoordinator
from .local import async_deploy_sentences, register_local_intents
from .settings import load as load_settings


def is_local_entry(entry: ConfigEntry) -> bool:
    return entry.data.get("kind") == "local"


def entry_capabilities(entry: ConfigEntry) -> tuple[str, ...]:
    if is_local_entry(entry):
        return ()
    stored = entry.data.get("capabilities")
    if stored is None:
        # Existing weather-only entries predate capability storage.
        return ("prepared-weather",)
    if not isinstance(stored, list):
        return ()
    return tuple(c for c in stored if isinstance(c, str) and c in SUPPORTED_CAPABILITIES)


def entry_platforms(entry: ConfigEntry) -> list[Platform]:
    capabilities = entry_capabilities(entry)
    platforms = []
    if "prepared-weather" in capabilities:
        platforms.append(Platform.SENSOR)
    if "jarvis-ai" in capabilities:
        platforms.extend([Platform.CONVERSATION, Platform.BINARY_SENSOR])
    return platforms


async def async_setup(hass: HomeAssistant, config: dict) -> bool:
    """Set up local intents and sentences with or without YAML configuration."""
    await async_deploy_sentences(hass)
    settings = load_settings(hass)
    raw = config.get("diwie_ai_broker")
    if raw is not None:
        if not isinstance(raw, dict):
            return False
        from uuid import UUID
        import re
        entity = raw.get("weather_entity")
        instance = raw.get("weather_broker_instance_id")
        if not isinstance(entity, str) or not re.fullmatch(r"weather\.[a-z0-9_]+", entity):
            return False
        if instance is not None:
            try:
                instance = str(UUID(instance))
            except (ValueError, TypeError, AttributeError):
                return False
        if not settings.get("weather_entity"):
            settings["weather_entity"] = entity
        register_local_intents(hass, settings, instance)
        return True
    register_local_intents(hass, settings)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    if is_local_entry(entry):
        entry.runtime_data = None
        register_local_intents(hass, load_settings(hass))
        return True
    capabilities = entry_capabilities(entry)
    platforms = entry_platforms(entry)
    if "prepared-weather" in capabilities:
        coordinator = BrokerCoordinator(hass, entry)
        await coordinator.async_config_entry_first_refresh()
        entry.runtime_data = coordinator
    elif "jarvis-ai" in capabilities:
        coordinator = JarvisStatusCoordinator(hass, entry)
        await coordinator.async_refresh()
        entry.runtime_data = coordinator
    else:
        entry.runtime_data = None
    if platforms:
        await hass.config_entries.async_forward_entry_setups(entry, platforms)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    platforms = entry_platforms(entry)
    if not platforms:
        return True
    return await hass.config_entries.async_unload_platforms(entry, platforms)
