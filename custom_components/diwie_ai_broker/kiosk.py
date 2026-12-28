"""Read-only, deterministic kiosk queries using configurable entities."""
from decimal import Decimal, InvalidOperation

from .settings import load as load_settings


def number(state):
    try:
        v = Decimal(state.state)
        return v if v.is_finite() else None
    except (AttributeError, InvalidOperation, ValueError):
        return None


def answer(get, key, config=None):
    config = config or {}
    kiosk = config.get("kiosk", {}) if isinstance(config, dict) else {}
    temperatures = kiosk.get("temperatures", {})
    if key in temperatures:
        item = temperatures.get(key) or {}
        label = str(item.get("label") or key)
        entity = item.get("entity")
        if not isinstance(entity, str) or not entity:
            return f"{label} ist gerade kein Temperaturmesswert verfügbar."
        s = get(entity)
        v = number(s)
        if v is None or s.attributes.get("unit_of_measurement") != "\u00b0C":
            return f"{label} ist gerade kein Temperaturmesswert verfügbar."
        return f"{label} sind es {v:.1f}".replace(".", ",") + " Grad."
    if key == "fuel":
        stations = kiosk.get("fuel_stations", [])
        prices = []
        if isinstance(stations, list):
            for item in stations:
                if not isinstance(item, dict):
                    continue
                label = str(item.get("label") or "Tankstelle")
                entity = item.get("entity")
                if not isinstance(entity, str) or not entity:
                    continue
                s = get(entity)
                v = number(s)
                if v is not None and v > 0 and s.attributes.get("unit_of_measurement") == "\u20ac":
                    prices.append((v, label))
        if not prices:
            return "Mir liegen gerade keine E10-Preise vor."
        v, label = min(prices)
        return f"Von den {len(prices)} Tankstellen mit verfügbaren Preisen ist {label} mit {v:.3f}".replace(".", ",") + " Euro pro Liter E10 am günstigsten."
    if key == "warnings":
        entities = [e for e in kiosk.get("warning_entities", []) if isinstance(e, str) and e]
        if not entities:
            return "Es sind keine Warnsensoren konfiguriert."
        states = [get(entity) for entity in entities]
        active = sum(s is not None and s.state == "on" for s in states)
        if active:
            return f"Es gibt {active} aktive Warnungen. Einzelheiten stehen im Kiosk."
        if all(s is not None and s.state == "off" for s in states):
            return "Die Warnsensoren melden derzeit keine aktiven Warnungen."
        return "Der Warnstatus ist derzeit nicht vollständig verfügbar."
    if key == "vacuum":
        name = str(kiosk.get("vacuum_name") or "Staubsauger")
        status_entity = kiosk.get("vacuum_status_entity")
        s = get(status_entity) if isinstance(status_entity, str) and status_entity else None
        status = {
            "charging": f"{name} lädt.",
            "cleaning": f"{name} reinigt.",
            "docked": f"{name} ist an der Station.",
            "returning": f"{name} fährt zur Station.",
            "returning_home": f"{name} fährt zur Station.",
            "idle": f"{name} wartet.",
            "paused": f"{name} pausiert.",
        }
        return status.get(getattr(s, "state", None), f"Der Status von {name} ist gerade nicht eindeutig verfügbar.")
    if key in ("water", "fridge"):
        name = str(kiosk.get("vacuum_name") or "Staubsauger")
        entity = kiosk.get("vacuum_water_entity") if key == "water" else kiosk.get("fridge_entity")
        state = getattr(get(entity), "state", None) if isinstance(entity, str) and entity else None
        if state not in ("on", "off"):
            return "Der Sensor ist gerade nicht verfügbar."
        if key == "water":
            return f"{name} meldet Wasserknappheit." if state == "on" else f"{name} meldet keine Wasserknappheit."
        return "Die Kühlschranktür ist offen." if state == "on" else "Die Kühlschranktür ist geschlossen."
    raise ValueError("Unsupported kiosk question")


QUESTIONS = {
    "DiwieKioskKitchen": ("kitchen", ["Wie warm ist es in der Küche"]),
    "DiwieKioskLiving": ("living", ["Wie warm ist es im Wohnzimmer", "Wie warm ist es in der Stube"]),
    "DiwieKioskOutside": ("outside", ["Wie warm ist es draußen", "Wie kalt ist es draußen"]),
    "DiwieKioskGarden": ("garden", ["Wie warm ist es im Gartenhaus"]),
    "DiwieKioskFuel": ("fuel", ["Wo ist E10 am günstigsten", "Wo kann ich am günstigsten E10 tanken"]),
    "DiwieKioskWarnings": ("warnings", ["Gibt es eine Wetterwarnung", "Gibt es Warnungen"]),
    "DiwieKioskVacuum": ("vacuum", ["Was macht der Staubsauger", "Was macht Rocki"]),
    "DiwieKioskWater": ("water", ["Fehlt dem Staubsauger Wasser", "Braucht der Staubsauger Wasser", "Fehlt Rocki Wasser", "Braucht Rocki Wasser"]),
    "DiwieKioskFridge": ("fridge", ["Ist der Kühlschrank offen", "Ist die Kühlschranktür offen"]),
}


def register_kiosk_intents(hass):
    from homeassistant.helpers import intent

    config = load_settings(hass)

    class KioskIntent(intent.IntentHandler):
        def __init__(self, name, key):
            self.intent_type = name
            self.key = key

        async def async_handle(self, request):
            response = request.create_response()
            response.async_set_speech(answer(hass.states.get, self.key, config))
            return response

    for name, (key, _) in QUESTIONS.items():
        intent.async_register(hass, KioskIntent(name, key))
