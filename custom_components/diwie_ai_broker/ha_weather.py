"""Home Assistant forecast adapter using the local weather service."""
import asyncio
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from .local_weather import local_answer, UNAVAILABLE

async def get_local_weather(hass, entity_id, key):
    from homeassistant.exceptions import HomeAssistantError
    try:
        state = hass.states.get(entity_id)
        if state is None or state.state in ("unknown", "unavailable"):
            return UNAVAILABLE
        async with asyncio.timeout(3):
            result = await hass.services.async_call(
                "weather", "get_forecasts",
                {"entity_id": entity_id, "type": "daily"},
                blocking=True, return_response=True,
            )
        forecasts = result[entity_id]["forecast"]
        if not isinstance(forecasts, list):
            return UNAVAILABLE
        return local_answer(key, forecasts, ZoneInfo(hass.config.time_zone),
                            datetime.now(timezone.utc),
                            state.attributes.get("temperature_unit"),
                            state.attributes.get("precipitation_unit"))
    except (HomeAssistantError, TimeoutError, ValueError, KeyError, TypeError, OSError):
        return UNAVAILABLE
