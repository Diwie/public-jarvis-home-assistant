"""Local persistent memory for Jarvis: remember, recall and forget notes."""
from __future__ import annotations

import asyncio
import re
from datetime import datetime

STORE_KEY = "diwie_ai_broker.memory"
STORE_VERSION = 1
MAX_NOTES = 100
MAX_TEXT_LENGTH = 400
DEFAULT_LIST_LIMIT = 5
STOPWORDS = frozenset("""
aber alle allem allen aller alles als also am an ander andere anderem anderen anderer anderes
auch auf aus bei beim bin bis bist bitte da dabei dadurch dafür dagegen daher dahin damals
damit danach daran darauf daraus darf darin darüber darunter das dass davon dazu dein deine
deinem deinen deiner deines dem den denn der des dich die dies diese diesem diesen dieser
dieses dir doch dort du durch ein eine einem einen einer eines ein paar er es etwas euch
für gegen gemerkt gespeichert gedächtnis gewesen hab habe haben hast hat hatte hatten hier hin hinter ich ihm ihn ihnen ihr ihre
ihrem ihren ihrer ihres im in ist ja jede jedem jeden jeder jedes jener jenes jetzt kann
kein keine keinem keinen keiner kein es können könnte machen man manche mancher manches
mein meine meinem meinen meiner meines mich mir mit muss musste nach nicht nichts noch nun
nur ob oder ohne schon sehr sein seine seinem seinen seiner seines selbst sich sie sind so
solche solchem solchen solcher solches soll sollen sollte sondern sonst steht über um und uns
unser unsere unserem unseren unserer unseres unter viel vom von vor wann war waren warst
was weg weil weiter welche welchem welchen welcher welches wem wen wenig wenn wer werde
werden wie wieder will wir wird wirst wo wohl wollen wollte würde würden zu zum zur zwar
zwischen
""".split())


def clean_text(value):
    """Normalize a note or topic and bound its length."""
    text = " ".join(str(value or "").split())
    text = re.sub(r"^(?:,\s*)?dass\s+", "", text, flags=re.IGNORECASE)
    return text[:MAX_TEXT_LENGTH].rstrip(" .!?;,")


def tokens(value):
    """Return searchable lowercase words without common filler words."""
    words = re.findall(r"[0-9a-zäöüß]+", str(value or "").casefold())
    return [word for word in words if len(word) > 1 and word not in STOPWORDS]


def _token_matches(token, note_tokens):
    if token in note_tokens:
        return True
    return len(token) >= 4 and any(word.startswith(token) for word in note_tokens)


def _score(note, query_tokens):
    note_tokens = set(tokens(note.get("text", "")))
    return sum(1 for token in query_tokens if _token_matches(token, note_tokens))


def remember(notes, text, now):
    """Add a note unless it is empty or already known."""
    clean = clean_text(text)
    if not clean:
        return list(notes), "Ich habe nichts zum Merken verstanden.", False
    if any(note.get("text", "").casefold() == clean.casefold() for note in notes):
        return list(notes), "Das habe ich mir schon gemerkt.", False
    entry = {"text": clean, "created": now.isoformat()}
    updated = (list(notes) + [entry])[-MAX_NOTES:]
    return updated, f"Gemerkt: {clean}.", True


def list_answer(notes, limit=DEFAULT_LIST_LIMIT):
    if not notes:
        return "Ich habe mir noch nichts gemerkt."
    recent = list(reversed(notes))[:limit]
    answer = "Ich habe mir gemerkt: " + ". ".join(note["text"] for note in recent) + "."
    if len(notes) > limit:
        answer += f" Insgesamt sind es {len(notes)} Notizen."
    return answer


def recall(notes, query):
    """Answer a memory question, newest matching notes first."""
    query_tokens = tokens(query)
    if not query_tokens:
        return list_answer(notes)
    scored = [
        (_score(note, query_tokens), index, note)
        for index, note in enumerate(notes)
    ]
    hits = [
        note
        for score, _, note in sorted(scored, key=lambda item: (item[0], item[1]), reverse=True)
        if score > 0
    ][:3]
    if not hits:
        return "Dazu habe ich mir nichts gemerkt."
    if len(hits) == 1:
        return f"Dazu habe ich mir gemerkt: {hits[0]['text']}."
    return "Dazu habe ich mir gemerkt: " + ". ".join(note["text"] for note in hits) + "."


def is_forget_all(query):
    text = re.sub(r"^(?:bitte\s+)?(?:vergiss|vergessen|vergesse)\s+", "",
                  clean_text(query), flags=re.IGNORECASE)
    return text.casefold() in ("alles", "alle", "sämtliche", "alle notizen")


def forget_all(notes):
    if not notes:
        return [], "Ich habe mir noch nichts gemerkt."
    return [], f"Ich habe {len(notes)} Notizen vergessen."


def forget(notes, query):
    """Remove the best matching notes, leaving unrelated notes untouched."""
    query_tokens = tokens(query)
    if not query_tokens:
        return list(notes), "Dazu habe ich mir nichts gemerkt."
    scored = [
        (index, note, _score(note, query_tokens))
        for index, note in enumerate(notes)
    ]
    best = max(score for _, _, score in scored)
    if best == 0:
        return list(notes), "Dazu habe ich mir nichts gemerkt."
    removed = [note for _, note, score in scored if score == best]
    remaining = [note for _, note, score in scored if score != best]
    return remaining, "Vergessen: " + ". ".join(note["text"] for note in removed) + "."


def register_memory_intents(hass):
    """Register memory intents backed by Home Assistant's local storage."""
    from homeassistant.helpers import intent
    from homeassistant.helpers.storage import Store

    store = Store(hass, STORE_VERSION, STORE_KEY)
    lock = asyncio.Lock()
    notes = None

    async def load_notes():
        nonlocal notes
        if notes is None:
            data = await store.async_load()
            raw = data.get("notes", []) if isinstance(data, dict) else []
            notes = [
                {"text": str(item["text"])[:MAX_TEXT_LENGTH],
                 "created": str(item.get("created", ""))}
                for item in raw
                if isinstance(item, dict) and isinstance(item.get("text"), str)
                and item["text"].strip()
            ][-MAX_NOTES:]
        return notes

    async def handle(action, value):
        nonlocal notes
        async with lock:
            current = await load_notes()
            changed = False
            if action == "remember":
                updated, speech, changed = remember(
                    current, value, datetime.now().astimezone())
            elif action == "recall":
                updated, speech = current, recall(current, value)
            elif action == "forget" and is_forget_all(value):
                updated, speech = forget_all(current)
                changed = bool(current)
            elif action == "forget":
                updated, speech = forget(current, value)
                changed = updated != current
            else:
                raise ValueError("Unsupported memory action")
            if changed:
                notes = updated
                await store.async_save({"notes": updated})
            return speech

    class MemoryIntent(intent.IntentHandler):
        def __init__(self, name, action, slot):
            self.intent_type = name
            self.action = action
            self.slot = slot

        async def async_handle(self, request):
            slot = request.slots.get(self.slot)
            if isinstance(slot, dict):
                value = slot.get("value", "")
            else:
                value = getattr(slot, "value", "")
            response = request.create_response()
            response.async_set_speech(
                await handle(self.action, value if isinstance(value, str) else str(value)))
            return response

    intent.async_register(hass, MemoryIntent("JarvisMemoryRemember", "remember", "text"))
    intent.async_register(hass, MemoryIntent("JarvisMemoryRecall", "recall", "topic"))
    intent.async_register(hass, MemoryIntent("JarvisMemoryForget", "forget", "topic"))
