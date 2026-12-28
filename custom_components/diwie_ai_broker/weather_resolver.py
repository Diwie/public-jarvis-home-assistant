"""Resolve a supported weather question using broker or local weather."""
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .answers import ANSWER_KEYS, get_answer
from .ha_weather import get_local_weather

async def resolve_weather(hass, key, entity_id, broker_entry=None):
    if key not in ANSWER_KEYS:
        raise ValueError("Unsupported weather question")
    if not entity_id.startswith("weather."):
        raise ValueError("Weather entity required")
    async def fallback(answer_key):
        return await get_local_weather(hass, entity_id, answer_key)
    if broker_entry is None:
        return await fallback(key)
    return await get_answer(async_get_clientsession(hass), broker_entry.data, key, fallback)
