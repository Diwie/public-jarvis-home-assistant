"""Local music status and control for a Plexamp media player."""

import asyncio
import re
import time
import unicodedata

from .settings import load as load_settings

PLAYLIST_TIMEOUT = 20
PLAYLIST_CACHE_TTL = 120
STOPWORDS = frozenset({
    "die", "der", "das", "den", "dem", "ein", "eine", "und", "mit", "von",
    "fur", "für", "the", "playlist", "musik", "lied", "lieder",
})
VOLUME_STEP = 0.05


class TTLCache:
    """Single-value cache with a short monotonic lifetime."""

    def __init__(self, ttl):
        self.ttl = ttl
        self._value = None
        self._expires_at = 0.0

    def get(self, now=None):
        now = time.monotonic() if now is None else now
        if self._value is None or now >= self._expires_at:
            return None
        return self._value

    def set(self, value, now=None):
        now = time.monotonic() if now is None else now
        self._value = value
        self._expires_at = now + self.ttl

    def clear(self):
        self._value = None
        self._expires_at = 0.0


async def cached_playlists(fetch, cache, lock, timeout=PLAYLIST_TIMEOUT):
    """Return playlists from a short-lived cache or fetch them once."""
    cached = cache.get()
    if cached is not None:
        return cached
    async with lock:
        cached = cache.get()
        if cached is not None:
            return cached
        try:
            result = await asyncio.wait_for(fetch(), timeout=timeout)
        except Exception:
            return None
        playlists = extract_playlists(result)
        cache.set(playlists)
        return playlists


def clean_label(value):
    """Trim whitespace and leading emoji/symbols for speech."""
    if not isinstance(value, str):
        return ""
    text = re.sub(r"^[\W_]+", "", value.strip(), flags=re.UNICODE)
    return re.sub(r"\s+", " ", text).strip(" -–—:")


def normalize(value):
    """Case- and punctuation-insensitive form for playlist matching."""
    if not isinstance(value, str):
        return ""
    text = unicodedata.normalize("NFKC", value).casefold()
    text = text.replace("&", " und ").replace("'", "").replace("’", "")
    text = "".join(ch if ch.isalnum() else " " for ch in text)
    return " ".join(text.split())


def extract_playlists(response):
    """Read the playable [content_id, title] pairs from the script response."""
    if not isinstance(response, dict):
        return []
    containers = [response]
    containers.extend(v for v in response.values() if isinstance(v, dict))
    items = None
    for container in containers:
        raw = container.get("playlists")
        if isinstance(raw, list):
            items = raw
            break
    if not items:
        return []
    playlists = []
    for item in items:
        if (isinstance(item, (list, tuple)) and len(item) >= 2
                and isinstance(item[0], str) and isinstance(item[1], str)
                and item[0].strip() and item[1].strip()):
            playlists.append((item[0], item[1]))
    return playlists


def match_playlist(query, playlists):
    """Pick the best matching playlist for a spoken name, or None."""
    wanted = normalize(query)
    if len(wanted) < 3 or wanted in STOPWORDS:
        return None
    wanted_tokens = wanted.split()
    wanted_set = set(wanted_tokens)
    best = None
    best_score = 0
    for content_id, title in playlists:
        candidate = normalize(title)
        if not candidate:
            continue
        if wanted == candidate:
            score = 100000 - len(candidate)
        elif candidate.startswith(wanted):
            score = 60000 + 100 * len(wanted) - len(candidate)
        elif wanted in candidate:
            score = 50000 + 100 * len(wanted) - len(candidate)
        elif candidate in wanted and len(candidate) >= 3:
            score = 40000 + 100 * len(candidate) - len(wanted)
        else:
            if not wanted_set.issubset(set(candidate.split())):
                continue
            score = 30000 + 100 * len(wanted_set) - abs(
                len(candidate.split()) - len(wanted_tokens))
        if score > best_score:
            best_score = score
            best = (content_id, title)
    return best


def status_answer(state):
    """Describe the current state of the configured music player."""
    if state is None:
        return "Den Musikplayer finde ich gerade nicht."
    current = getattr(state, "state", None)
    attrs = getattr(state, "attributes", None) or {}
    if current in ("unavailable", "unknown"):
        return "Der Musikplayer ist gerade nicht erreichbar."
    title = " ".join(str(attrs.get("media_title") or "").split())
    artist = " ".join(str(attrs.get("media_artist") or "").split())
    if current == "playing":
        if title and artist:
            return f"Gerade läuft {title} von {artist}."
        if title:
            return f"Gerade läuft {title}."
        return "Die Musik spielt gerade."
    if current == "paused":
        if title and artist:
            return f"Pausiert ist {title} von {artist}."
        if title:
            return f"Pausiert ist {title}."
        return "Die Musik ist pausiert."
    if current in ("idle", "off", "standby"):
        return "Gerade spielt keine Musik."
    if current == "buffering":
        return "Die Musik wird gerade geladen."
    return "Der Musikstatus ist gerade unklar."


def volume_target(current, direction):
    """Return clamped volume after a small step, or None if unknown."""
    if isinstance(current, bool) or not isinstance(current, (int, float)):
        return None
    value = min(1.0, max(0.0, float(current)))
    if direction > 0:
        return min(1.0, round(value + VOLUME_STEP, 2))
    return max(0.0, round(value - VOLUME_STEP, 2))


def register_music_intents(hass):
    """Register local music status, controls and playlist playback."""
    from homeassistant.helpers import intent
    settings = load_settings(hass)
    music_settings = settings.get("music", {})
    media_player = str(music_settings.get("media_player") or "")
    playlists_script = str(music_settings.get("playlists_script") or "")

    async def call_service(domain, service, data):
        return await hass.services.async_call(
            domain, service, data, blocking=True)

    last_volume = {"at": 0.0, "reported": None, "target": None}
    playlist_cache = TTLCache(PLAYLIST_CACHE_TTL)
    playlist_lock = asyncio.Lock()

    async def get_playlists():
        if not playlists_script:
            return None
        script = playlists_script.split(".", 1)
        if len(script) != 2 or script[0] != "script":
            return None
        return await cached_playlists(
            lambda: hass.services.async_call(
                "script", script[1], {},
                blocking=True, return_response=True),
            playlist_cache, playlist_lock)

    async def handle(action, query=""):
        state = hass.states.get(media_player) if media_player else None
        current = getattr(state, "state", None)
        if action == "status":
            return status_answer(state)
        if action == "playlists":
            playlists = await get_playlists()
            if playlists is None:
                return "Die Playlist-Daten sind gerade nicht verfügbar."
            if not playlists:
                return "Es sind gerade keine Playlists verfügbar."
            return (f"Ich habe {len(playlists)} Playlists. "
                    "Sage mir den Namen der Playlist, die ich spielen soll.")
        if state is None or current in ("unavailable", "unknown"):
            return "Der Musikplayer ist gerade nicht erreichbar."
        try:
            if action == "play":
                if current == "playing":
                    return "Die Musik spielt bereits."
                if current == "paused":
                    await call_service(
                        "media_player", "media_play",
                        {"entity_id": media_player})
                    return "Ich setze die Musik fort."
                return ("Es ist gerade keine Musik geladen. "
                        "Sage mir, welche Playlist ich spielen soll.")
            if action == "pause":
                if current == "playing":
                    await call_service(
                        "media_player", "media_pause",
                        {"entity_id": media_player})
                    return "Ich pausiere die Musik."
                if current == "paused":
                    return "Die Musik ist bereits pausiert."
                return "Gerade spielt keine Musik."
            if action in ("next", "previous"):
                if current not in ("playing", "paused", "buffering"):
                    return "Es spielt gerade keine Musik."
                service = ("media_next_track" if action == "next"
                           else "media_previous_track")
                await call_service(
                    "media_player", service, {"entity_id": media_player})
                return ("Nächster Titel." if action == "next"
                        else "Vorheriger Titel.")
            if action in ("louder", "quieter"):
                attrs = getattr(state, "attributes", None) or {}
                reported = attrs.get("volume_level")
                if (isinstance(reported, bool)
                        or not isinstance(reported, (int, float))):
                    return "Die aktuelle Lautstärke ist gerade nicht verfügbar."
                reported = float(reported)
                now = time.monotonic()
                recent = (
                    last_volume["target"] is not None
                    and last_volume["reported"] is not None
                    and now - last_volume["at"] < 15
                    and abs(reported - last_volume["reported"]) < 0.001
                )
                current_volume = (last_volume["target"] if recent
                                  else reported)
                direction = 1 if action == "louder" else -1
                target = volume_target(current_volume, direction)
                if target is None:
                    return "Die aktuelle Lautstärke ist gerade nicht verfügbar."
                if abs(target - current_volume) < 0.001:
                    return ("Die Lautstärke ist bereits am Maximum."
                            if direction > 0
                            else "Die Lautstärke ist bereits am Minimum.")
                await call_service(
                    "media_player", "volume_set",
                    {"entity_id": media_player, "volume_level": target})
                last_volume.update(
                    at=now, reported=reported, target=target)
                return (f"Ich stelle die Lautstärke auf "
                        f"{round(target * 100)} Prozent.")
            if action == "playlist":
                playlists = await get_playlists()
                if playlists is None:
                    return "Die Playlist-Daten sind gerade nicht verfügbar."
                match = match_playlist(query, playlists)
                if match is None:
                    return "Diese Playlist habe ich nicht gefunden."
                content_id, title = match
                await call_service(
                    "media_player", "play_media",
                    {"entity_id": media_player,
                     "media_content_id": content_id,
                     "media_content_type": "playlist"})
                label = clean_label(title) or "Playlist"
                return f"Ich spiele die Playlist {label}."
        except Exception:
            return "Das hat gerade nicht geklappt."
        return "Diese Musikaktion kenne ich nicht."

    class MusicIntent(intent.IntentHandler):
        def __init__(self, name, action, slot=None):
            self.intent_type = name
            self.action = action
            self.slot = slot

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
            response.async_set_speech(await handle(self.action, query))
            return response

    intent.async_register(hass, MusicIntent("JarvisMusicStatus", "status"))
    intent.async_register(hass, MusicIntent("JarvisMusicPlay", "play"))
    intent.async_register(hass, MusicIntent("JarvisMusicPause", "pause"))
    intent.async_register(hass, MusicIntent("JarvisMusicNext", "next"))
    intent.async_register(hass, MusicIntent("JarvisMusicPrevious", "previous"))
    intent.async_register(hass, MusicIntent("JarvisMusicLouder", "louder"))
    intent.async_register(hass, MusicIntent("JarvisMusicQuieter", "quieter"))
    intent.async_register(hass, MusicIntent("JarvisMusicPlaylists", "playlists"))
    intent.async_register(
        hass, MusicIntent("JarvisMusicPlaylist", "playlist", "playlist"))
