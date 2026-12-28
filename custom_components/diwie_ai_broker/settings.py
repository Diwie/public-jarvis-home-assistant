"""Runtime settings for the public Jarvis integration.

Household-specific entity IDs are stored in ``/config/jarvis.json`` and can be
edited through the Home Assistant configuration/options flow or manually.
"""
from __future__ import annotations

import copy
import json
import os
from pathlib import Path

DEFAULTS = {
    "weather_entity": "",
    "shopping_todo_entity": "",
    "calendar": {
        "family": [],
        "school": [],
        "choir": [],
        "birthday": [],
        "holiday": [],
        "vacation": [],
        "waste": [],
        "extra": [],
    },
    "kiosk": {
        "temperatures": {},
        "fuel_stations": [],
        "warning_entities": [],
        "vacuum_name": "Staubsauger",
        "vacuum_status_entity": "",
        "vacuum_water_entity": "",
        "fridge_entity": "",
    },
    "music": {
        "media_player": "",
        "playlists_script": "script.jarvis_plex_playlists",
    },
    "radio": {
        "media_player": "",
        "radio_name": "Alexa",
    },
}


def _merge(base, override):
    if isinstance(base, dict) and isinstance(override, dict):
        result = copy.deepcopy(base)
        for key, value in override.items():
            result[key] = _merge(result[key], value) if key in result else copy.deepcopy(value)
        return result
    return copy.deepcopy(override)


def config_path(hass=None):
    if hass is not None:
        return Path(hass.config.path("jarvis.json"))
    return Path(os.environ.get("JARVIS_CONFIG", "/config/jarvis.json"))


def load(hass=None):
    """Load merged settings; missing or invalid files fall back to defaults."""
    path = config_path(hass)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    return _merge(DEFAULTS, data)


def save(hass, data):
    """Write settings atomically to /config/jarvis.json."""
    path = config_path(hass)
    merged = _merge(DEFAULTS, data)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(merged, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    temporary.replace(path)
    return merged
