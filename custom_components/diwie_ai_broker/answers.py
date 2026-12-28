"""Prepared answers with bounded latency and a local fallback."""
import asyncio
from datetime import datetime, timedelta, timezone

import aiohttp

from .api import _fetch_json

ANSWER_KEYS = frozenset(
    f"weather.{kind}{day}"
    for kind in ("", "temperature.", "umbrella.", "rain.")
    for day in ("today", "tomorrow")
)

def validate_answer(data, now):
    text = data["text"]
    if not isinstance(text, str) or not text.strip() or len(text) > 1024 or any(ord(c) < 32 for c in text):
        raise ValueError("Invalid answer text")
    prepared = datetime.fromisoformat(data["preparedAt"])
    expires = datetime.fromisoformat(data["validUntil"])
    if prepared.tzinfo is None or expires.tzinfo is None:
        raise ValueError("Missing timezone")
    if not prepared <= now < expires or expires - prepared > timedelta(minutes=35):
        raise ValueError("Invalid answer validity")
    return text

async def get_answer(session, settings, key, fallback):
    if key not in ANSWER_KEYS:
        raise ValueError("Unsupported prepared answer")
    try:
        # Keep speech responsive even if the broker is offline.
        async with asyncio.timeout(1.5):
            data = await _fetch_json(session, settings["host"], settings["port"],
                settings["token"], settings["fingerprint"], "/api/v1/prepared-weather/" + key)
            return validate_answer(data, datetime.now(timezone.utc))
    except (aiohttp.ClientError, OSError, TimeoutError, ValueError, KeyError, TypeError):
        return await fallback(key)
