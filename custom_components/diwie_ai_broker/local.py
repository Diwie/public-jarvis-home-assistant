"""Shared local setup: deploy German sentences and register native intents."""
from __future__ import annotations

from pathlib import Path

from .settings import load as load_settings

SENTENCE_SOURCE = Path(__file__).parent / "sentences" / "de"


def _deploy_sentences(target_dir):
    """Copy bundled German custom sentences into the HA configuration folder."""
    target = Path(target_dir)
    target.mkdir(parents=True, exist_ok=True)
    copied = []
    for source in sorted(SENTENCE_SOURCE.glob("*.yaml")):
        content = source.read_bytes()
        destination = target / source.name
        try:
            unchanged = destination.is_file() and destination.read_bytes() == content
        except OSError:
            unchanged = False
        if not unchanged:
            destination.write_bytes(content)
            copied.append(source.name)
    return copied


async def async_deploy_sentences(hass):
    """Deploy custom sentences without blocking the event loop."""
    target = hass.config.path("custom_sentences", "de")
    return await hass.async_add_executor_job(_deploy_sentences, target)


def register_local_intents(hass, settings=None, weather_instance_id=None):
    """Register all local Jarvis intents; safe to call again after reload."""
    from .calendar import register_calendar_intents
    from .holidays import register_date_intents
    from .intent import register_weather_intents
    from .kiosk import register_kiosk_intents
    from .memory import register_memory_intents
    from .music import register_music_intents
    from .radio import register_radio_intents
    from .shopping import register_shopping_intents

    settings = settings or load_settings(hass)
    weather_entity = settings.get("weather_entity")
    if isinstance(weather_entity, str):
        weather_entity = weather_entity.strip()
    else:
        weather_entity = ""
    register_weather_intents(hass, weather_entity or None, weather_instance_id)
    register_kiosk_intents(hass)
    register_calendar_intents(hass)
    register_memory_intents(hass)
    register_date_intents(hass)
    register_music_intents(hass)
    register_radio_intents(hass)
    register_shopping_intents(hass)
