"""Local radio commands forwarded to an Alexa media player via Home Assistant."""
import time

from .settings import load as load_settings

TUNEIN_PROVIDER = "TUNEIN"
VOLUME_STEP = 0.05
MAX_STATION_LENGTH = 80


def clean_station(text):
    if not isinstance(text, str):
        return ""
    station = " ".join(text.split()).strip(" \t.,!?;:-")
    if not 1 <= len(station) <= MAX_STATION_LENGTH:
        return ""
    if any(ord(c) < 32 or ord(c) == 127 for c in station):
        return ""
    return station


def station_phrase(station):
    station = clean_station(station)
    if not station:
        return ""
    if station.casefold().startswith("radio "):
        return station
    return "Radio " + station


def status_answer(state, name="Alexa"):
    if state is None:
        return f"Die {name} ist gerade nicht erreichbar."
    current = getattr(state, "state", None)
    if current in (None, "unavailable", "unknown", "off"):
        return f"Die {name} ist gerade nicht erreichbar."
    attrs = getattr(state, "attributes", None) or {}
    if current in ("playing", "paused", "buffering"):
        title = (attrs.get("media_title") or attrs.get("media_artist")
                 or attrs.get("media_album_name"))
        if isinstance(title, str):
            title = " ".join(title.split())
        else:
            title = ""
        if current == "paused":
            return (f"Das Radio ist pausiert: {title}." if title
                    else "Das Radio ist pausiert.")
        if title:
            return f"Im Radio läuft {title}."
        return "Das Radio läuft."
    return "Es läuft gerade kein Radio."


def volume_target(current, direction, step=VOLUME_STEP):
    if (isinstance(current, bool)
            or not isinstance(current, (int, float))
            or direction not in (-1, 1)):
        return None
    if direction > 0:
        return min(1.0, round(current + step, 2))
    return max(0.0, round(current - step, 2))


def register_radio_intents(hass):
    """Register local radio play/stop/status/volume intents."""
    from homeassistant.helpers import intent
    settings = load_settings(hass)
    radio_settings = settings.get("radio", {})
    radio_player = str(radio_settings.get("media_player") or "")
    radio_name = str(radio_settings.get("radio_name") or "Alexa")

    async def call_service(domain, service, data):
        return await hass.services.async_call(
            domain, service, data, blocking=True)

    last_volume = {"at": 0.0, "reported": None, "target": None}

    async def handle(action, query="", prefix=False):
        state = hass.states.get(radio_player) if radio_player else None
        if action == "status":
            return status_answer(state, radio_name)
        if state is None or getattr(state, "state", None) in (
                "unavailable", "unknown"):
            return f"Die {radio_name} ist gerade nicht erreichbar."
        try:
            if action == "play":
                station = clean_station(query)
                if not station:
                    return "Welchen Radiosender soll ich spielen?"
                phrase = station_phrase(station) if prefix else station
                await call_service(
                    "media_player", "play_media",
                    {"entity_id": radio_player,
                     "media_content_type": TUNEIN_PROVIDER,
                     "media_content_id": phrase})
                return f"Ich starte {phrase} über {radio_name}."
            if action == "stop":
                await call_service(
                    "media_player", "media_stop",
                    {"entity_id": radio_player})
                return "Ich schalte das Radio aus."
            if action in ("louder", "quieter"):
                attrs = getattr(state, "attributes", None) or {}
                reported = attrs.get("volume_level")
                if (isinstance(reported, bool)
                        or not isinstance(reported, (int, float))):
                    return "Die Radio-Lautstärke ist gerade nicht verfügbar."
                reported = float(reported)
                now = time.monotonic()
                recent = (
                    last_volume["target"] is not None
                    and last_volume["reported"] is not None
                    and now - last_volume["at"] < 15
                    and abs(reported - last_volume["reported"]) < 0.001
                )
                current = (last_volume["target"] if recent else reported)
                direction = 1 if action == "louder" else -1
                target = volume_target(current, direction)
                if target is None:
                    return "Die Radio-Lautstärke ist gerade nicht verfügbar."
                if abs(target - current) < 0.001:
                    return ("Die Radio-Lautstärke ist bereits am Maximum."
                            if direction > 0
                            else "Die Radio-Lautstärke ist bereits am Minimum.")
                await call_service(
                    "media_player", "volume_set",
                    {"entity_id": radio_player, "volume_level": target})
                last_volume.update(at=now, reported=reported, target=target)
                return (f"Ich stelle die Radio-Lautstärke auf "
                        f"{round(target * 100)} Prozent.")
        except Exception:
            return "Das Radio hat gerade nicht geklappt."
        return "Diese Radioaktion kenne ich nicht."

    class RadioIntent(intent.IntentHandler):
        def __init__(self, name, action, slot=None, prefix=False):
            self.intent_type = name
            self.action = action
            self.slot = slot
            self.prefix = prefix

        async def async_handle(self, request):
            query = ""
            if self.slot is not None:
                slot = request.slots.get(self.slot)
                if isinstance(slot, dict):
                    query = slot.get("value", "")
                else:
                    query = getattr(slot, "value", "")
                if not isinstance(query, str):
                    query = str(query)
            response = request.create_response()
            response.async_set_speech(
                await handle(self.action, query, self.prefix))
            return response

    intent.async_register(
        hass, RadioIntent("JarvisRadioPlay", "play", "station", prefix=True))
    intent.async_register(
        hass, RadioIntent("JarvisRadioStation", "play", "station"))
    intent.async_register(hass, RadioIntent("JarvisRadioStop", "stop"))
    intent.async_register(hass, RadioIntent("JarvisRadioStatus", "status"))
    intent.async_register(hass, RadioIntent("JarvisRadioLouder", "louder"))
    intent.async_register(hass, RadioIntent("JarvisRadioQuieter", "quieter"))
