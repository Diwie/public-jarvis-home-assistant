"""Local forecast fallback, independent of the broker."""
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import math

CONDITIONS = {
    "sunny": "sonnig", "partlycloudy": "teilweise bewölkt", "cloudy": "bewölkt",
    "rainy": "regnerisch", "pouring": "stark regnerisch", "snowy": "schneereich",
    "snowy-rainy": "mit Schneeregen", "fog": "neblig", "lightning": "gewitterhaft",
    "lightning-rainy": "gewitterhaft", "hail": "mit Hagel", "windy": "windig",
    "windy-variant": "windig", "clear-night": "klar",
}
UNAVAILABLE = "Dafür liegt mir gerade keine aktuelle Wettervorhersage vor."

def local_answer(key, forecasts, zone, now, temperature_unit, precipitation_unit):
    if temperature_unit not in ("°C", "°F"):
        return UNAVAILABLE
    today = key.endswith(".today")
    target = now.astimezone(zone).date() + timedelta(days=0 if today else 1)
    label = "Heute" if today else "Morgen"
    def number(value):
        return type(value) in (int, float) and math.isfinite(value)
    for forecast in forecasts:
        try:
            date = datetime.fromisoformat(forecast["datetime"])
            if date.tzinfo is None or date.astimezone(zone).date() != target:
                continue
        except (ValueError, KeyError, TypeError):
            continue
        if ".rain." in key:
            condition = forecast.get("condition")
            if condition in ("rainy", "pouring", "lightning-rainy", "snowy-rainy"):
                return f"{label} ist mit Regen zu rechnen."
            rain = forecast.get("precipitation")
            if not number(rain) or rain < 0 or precipitation_unit not in ("mm", "in"):
                return UNAVAILABLE
            threshold = 1 if precipitation_unit == "mm" else 1 / 25.4
            return f"{label} ist mit Regen zu rechnen." if rain >= threshold else f"{label} wird kein nennenswerter Regen erwartet."
        if ".umbrella." in key:
            condition = forecast.get("condition")
            rain = forecast.get("precipitation")
            if condition in ("rainy", "pouring", "lightning-rainy"):
                return f"{label} ist ein Regenschirm sinnvoll."
            if not number(rain) or rain < 0 or precipitation_unit not in ("mm", "in"):
                return UNAVAILABLE
            return f"{label} ist ein Regenschirm sinnvoll." if rain >= (1 if precipitation_unit == "mm" else 1/25.4) else f"{label} wird wenig Niederschlag erwartet."
        high, low = forecast.get("temperature"), forecast.get("templow")
        if not number(high):
            return UNAVAILABLE
        def degrees(value):
            if temperature_unit == "°F":
                value = (value - 32) * 5 / 9
            return f"{value:.1f}".rstrip("0").rstrip(".").replace(".", ",") + " Grad"
        temperatures = f"zwischen {degrees(low)} und {degrees(high)}" if number(low) and low <= high else f"bis zu {degrees(high)}"
        if ".temperature." in key:
            return f"{label} liegen die Temperaturen {temperatures}."
        return f"{label} wird es {CONDITIONS.get(forecast.get('condition'), 'mit unklarer Wetterlage')}, bei Temperaturen {temperatures}."
    return UNAVAILABLE
