"""Local German answers for holiday dates and countdowns."""

from datetime import date

HOLIDAYS = {
    "weihnachten": ("Weihnachten", (12, 25)),
    "heiligabend": ("Heiligabend", (12, 24)),
    "silvester": ("Silvester", (12, 31)),
    "neujahr": ("Neujahr", (1, 1)),
    "ostern": ("Ostern", None),
}
WEEKDAYS = (
    "Montag", "Dienstag", "Mittwoch", "Donnerstag",
    "Freitag", "Samstag", "Sonntag",
)
MONTHS = (
    "Januar", "Februar", "März", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Dezember",
)


def easter(year):
    """Return Gregorian Easter Sunday for a year."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    offset = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * offset) // 451
    month = (h + offset - 7 * m + 114) // 31
    day = ((h + offset - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def holiday_date(name, today):
    """Return display name and next occurrence on or after today."""
    label, fixed = HOLIDAYS[name.strip().casefold()]
    if fixed is not None:
        target = date(today.year, *fixed)
        if target < today:
            target = date(today.year + 1, *fixed)
    else:
        target = easter(today.year)
        if target < today:
            target = easter(today.year + 1)
    return label, target


def days_until(name, today):
    _, target = holiday_date(name, today)
    return (target - today).days


def countdown_answer(name, today):
    label, _ = holiday_date(name, today)
    days = days_until(name, today)
    if days == 0:
        return f"Heute ist {label}."
    if days == 1:
        return f"Morgen ist {label}."
    return f"Bis {label} sind es noch {days} Tage."


def date_answer(name, today):
    label, target = holiday_date(name, today)
    days = (target - today).days
    if days == 0:
        return f"Heute ist {label}."
    if days == 1:
        return f"Morgen ist {label}."
    when = f"{WEEKDAYS[target.weekday()]}, {target.day}. {MONTHS[target.month - 1]}"
    if target.year != today.year:
        when += f" {target.year}"
    return f"{label} ist am {when}."


ANSWERS = {
    "JarvisDaysUntil": countdown_answer,
    "JarvisHolidayDate": date_answer,
}


def register_date_intents(hass):
    """Register local holiday countdown and date intents."""
    from homeassistant.helpers import intent
    from homeassistant.util import dt as dt_util

    class HolidayIntent(intent.IntentHandler):
        def __init__(self, name, answer):
            self.intent_type = name
            self.answer = answer

        async def async_handle(self, request):
            slot = request.slots.get("holiday")
            if isinstance(slot, dict):
                value = slot.get("value", "")
            else:
                value = getattr(slot, "value", "")
            try:
                speech = self.answer(str(value), dt_util.now().date())
            except (KeyError, ValueError, TypeError, AttributeError):
                speech = "Diese Feiertagsfrage kann ich gerade nicht beantworten."
            response = request.create_response()
            response.async_set_speech(speech)
            return response

    for name, answer in ANSWERS.items():
        intent.async_register(hass, HolidayIntent(name, answer))
