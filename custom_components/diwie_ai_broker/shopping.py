"""Local shopping-list intents backed by Home Assistant's todo services."""
from __future__ import annotations

import re

from .settings import load as load_settings


def _slot_value(request, slot_name):
    slot = request.slots.get(slot_name)
    if isinstance(slot, dict):
        value = slot.get("value", "")
    else:
        value = getattr(slot, "value", "")
    return value if isinstance(value, str) else str(value)


def _entity(settings):
    entity = settings.get("shopping_todo_entity")
    return entity.strip() if isinstance(entity, str) and entity.strip() else ""


def _items_from_result(result, entity):
    if not isinstance(result, dict):
        return []
    container = result.get(entity)
    if isinstance(container, dict):
        items = container.get("items")
    else:
        items = result.get("items")
    return items if isinstance(items, list) else []


async def _get_items(hass, entity):
    result = await hass.services.async_call(
        "todo", "get_items", {"entity_id": entity},
        blocking=True, return_response=True,
    )
    return _items_from_result(result, entity)


def _open_summaries(items):
    return [
        str(item.get("summary", "")).strip()
        for item in items
        if isinstance(item, dict) and item.get("status") == "needs_action"
        and isinstance(item.get("summary"), str) and item.get("summary").strip()
    ]


def _split_articles(text):
    corrected = re.sub(r"(?i)^port(?=\s+und\s+butter$)", "Brot", text.strip())
    separated = re.sub(r",\s*|\s+und\s+", "|", corrected, flags=re.IGNORECASE)
    articles = [part.strip() for part in separated.split("|") if part.strip()]
    unique = []
    seen = set()
    for article in articles:
        key = article.lower()
        if key not in seen:
            seen.add(key)
            unique.append(article)
    return unique


async def handle(hass, action, item, entity):
    if not entity:
        return "Es ist keine Einkaufsliste konfiguriert."
    item = item.strip()
    if action != "read" and not item:
        return "Welchen Artikel meinst du?"
    try:
        items = await _get_items(hass, entity)
        open_summaries = _open_summaries(items)
        if action == "check":
            wanted = item.lower()
            entries = [entry.lower() for entry in open_summaries]
            if wanted in entries:
                return f"Ja, {item} steht auf deiner Einkaufsliste."
            return f"Nein, {item} steht nicht auf deiner Einkaufsliste."
        if action == "read":
            if not open_summaries:
                return "Deine Einkaufsliste ist leer."
            return "Auf deiner Einkaufsliste stehen: " + ". ".join(open_summaries) + "."
        if action == "add":
            articles = _split_articles(item)
            if not articles:
                return "Ich habe keinen Artikel verstanden. Was soll auf die Einkaufsliste?"
            existing = {entry.lower() for entry in open_summaries}
            answers = []
            new_keys = set()
            for article in articles:
                key = article.lower()
                if key in existing or key in new_keys:
                    answers.append(f"{article} steht bereits auf deiner Einkaufsliste.")
                    continue
                await hass.services.async_call(
                    "todo", "add_item", {"entity_id": entity, "item": article},
                    blocking=True,
                )
                new_keys.add(key)
                answers.append(f"{article} wurde hinzugefügt.")
            return " ".join(answers)
        if action == "complete":
            wanted = item.lower()
            matches = [
                entry for entry in items
                if isinstance(entry, dict) and entry.get("status") == "needs_action"
                and isinstance(entry.get("summary"), str)
                and entry["summary"].strip().lower() == wanted
                and isinstance(entry.get("uid"), str) and entry["uid"]
            ]
            for entry in matches:
                await hass.services.async_call(
                    "todo", "update_item",
                    {"entity_id": entity, "item": entry["uid"], "status": "completed"},
                    blocking=True,
                )
            if matches:
                return f"{item} wurde abgehakt."
            return f"{item} steht nicht auf deiner offenen Einkaufsliste."
    except Exception:
        return "Die Einkaufsliste ist gerade nicht erreichbar."
    return "Diese Einkaufslistenaktion kenne ich nicht."


def register_shopping_intents(hass):
    """Register native Assist handlers for the shopping-list YAML intents."""
    from homeassistant.helpers import intent

    settings = load_settings(hass)
    entity = _entity(settings)

    class ShoppingIntent(intent.IntentHandler):
        def __init__(self, name, action):
            self.intent_type = name
            self.action = action

        async def async_handle(self, request):
            response = request.create_response()
            response.async_set_speech(
                await handle(hass, self.action, _slot_value(request, "item"), entity)
            )
            return response

    intent.async_register(hass, ShoppingIntent("JarvisAlexaShoppingCheck", "check"))
    intent.async_register(hass, ShoppingIntent("JarvisAlexaShoppingRead", "read"))
    intent.async_register(hass, ShoppingIntent("JarvisAlexaShoppingAdd", "add"))
    intent.async_register(hass, ShoppingIntent("JarvisAlexaShoppingComplete", "complete"))
