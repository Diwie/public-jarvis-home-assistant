"""Local calendar answers for German Assist."""
import asyncio
import re
from datetime import datetime, date, time, timedelta
from time import monotonic

from .settings import load as load_settings

QUESTIONS = {
    "DiwieCalendarToday": ("all", 0, 1, ["Was steht heute an", "Welche Termine haben wir heute", "Welche Termine habe ich heute", "Habe ich heute Termine", "Haben wir heute Termine", "Was habe ich heute vor", "Was haben wir heute vor", "Was steht heute auf dem Kalender", "Was steht heute im Kalender"]),
    "DiwieCalendarTomorrow": ("all", 1, 1, ["Was steht morgen an", "Welche Termine haben wir morgen", "Welche Termine habe ich morgen", "Habe ich morgen Termine", "Haben wir morgen Termine", "Was habe ich morgen vor", "Was haben wir morgen vor", "Was steht morgen auf dem Kalender", "Was steht morgen im Kalender"]),
    "DiwieCalendarWeek": ("all", "week", 7, ["Was steht diese Woche an", "Welche Termine habe ich diese Woche", "Welche Termine haben wir diese Woche", "Habe ich diese Woche Termine", "Was habe ich diese Woche vor", "Was steht diese Woche im Kalender"]),
    "DiwieCalendarNextDays": ("all", 0, 7, ["Welche Termine haben wir in den nächsten sieben Tagen"]),
    "DiwieCalendarFamily": ("family", 0, 7, ["Welche Familientermine stehen an"]),
    "DiwieCalendarSchool": ("school", 0, 30, ["Welche Schultermine stehen an"]),
    "DiwieCalendarChoir": ("choir", 0, 90, ["Wann ist die nächste Chorprobe"]),
    "DiwieCalendarBirthday": ("birthday", 0, 30, ["Wer hat demnächst Geburtstag"]),
    "DiwieCalendarHoliday": ("holiday", 0, 366, ["Wann ist der nächste Feiertag"]),
    "DiwieCalendarVacation": ("vacation", 0, 366, ["Wann sind die nächsten Ferien"]),
    "DiwieCalendarWaste": ("waste", 0, 30, ["Wann wird der Müll abgeholt"]),
}
NEXT = {"choir", "holiday", "vacation", "waste"}
CACHE_TTL = 300
DAYS = ("Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag", "Samstag", "Sonntag")
MONTHS = ("Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August", "September", "Oktober", "November", "Dezember")

def parse(value, tz):
    if len(value) == 10:
        return datetime.combine(date.fromisoformat(value), time.min, tz), True
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return (dt.replace(tzinfo=tz) if dt.tzinfo is None else dt.astimezone(tz)), False

def bounds(now, offset, days):
    if offset == 'week':
        offset = -now.weekday()
    start = datetime.combine(now.date() + timedelta(days=offset), time.min, now.tzinfo)
    return start, start + timedelta(days=days)

def format_answer(results, failed, start, end, now, group):
    events = {}
    for item in results:
        try:
            a, all_day = parse(item["start"], now.tzinfo)
            b, _ = parse(item["end"], now.tzinfo)
            name = " ".join(str(item["summary"]).split())
            if not name or b <= start or a >= end or b <= a:
                continue
            if group in NEXT and b <= now:
                continue
            birthday = group == "birthday"
            name = re.sub(r"[🎂🎉🎈️]", "", name).strip()
            identity = re.sub(r"\s*\(\d{4}\)$", "", name).strip() if birthday else name
            spoken = identity if birthday else name
            if len(spoken) > 100:
                spoken = spoken[:100].rsplit(" ", 1)[0].rstrip(" ,;:") + " …"
            events.setdefault((identity.casefold(), a, b), (a, b, all_day, spoken))
        except (KeyError, ValueError, TypeError, AttributeError):
            failed = True
    ordered = sorted(events.values(), key=lambda e: (e[0], e[3]))
    if group in NEXT and ordered:
        first = ordered[0][0].date()
        ordered = [e for e in ordered if e[0].date() == first]
    if not ordered:
        return ("Die Kalender konnten nicht vollständig abgefragt werden." if failed
                else "Im abgefragten Zeitraum sind keine Termine eingetragen.")
    def describe(e):
        a,b,all_day,name = e
        when = f"{DAYS[a.weekday()]}, {a.day}. {MONTHS[a.month-1]}"
        if not all_day:
            when += f" um {a.hour} Uhr" + (f" {a.minute:02d}" if a.minute else "")
        if a <= now < b and group == "vacation":
            when = "bereits laufend, bis " + f"{(b-timedelta(days=1)).day}. {MONTHS[(b-timedelta(days=1)).month-1]}"
        if b <= now and group not in NEXT:
            when += ", bereits vorbei"
        elif a <= now < b and not all_day and group not in NEXT:
            when += ", läuft gerade"
        return f"{when}: {name}"
    text = ". ".join(describe(e) for e in ordered[:8]) + "."
    if len(ordered)>8:
        text += f" Dazu kommen {len(ordered)-8} weitere Termine."
    if failed:
        text += " Einige Kalendereinträge konnten nicht vollständig abgefragt werden."
    return text

def register_calendar_intents(hass):
    from homeassistant.helpers import intent
    from homeassistant.util import dt as dt_util
    from homeassistant.helpers.event import async_track_time_interval
    settings = load_settings(hass)
    calendar_settings = settings.get("calendar", {})
    groups = {
        name: tuple(str(e) for e in calendar_settings.get(name, []) if isinstance(e, str) and e)
        for name in ("family", "school", "choir", "birthday", "holiday", "vacation", "waste")
    }
    extra = tuple(str(e) for e in calendar_settings.get("extra", []) if isinstance(e, str) and e)
    all_entities = tuple(dict.fromkeys(e for group_entities in groups.values() for e in group_entities)) + extra
    cache = {}
    lock = asyncio.Lock()

    async def resolve(spec, refresh=False):
        group, offset, days, _ = spec
        now = dt_util.now()
        start,end = bounds(now,offset,days)
        key = (group,start,end)
        async with lock:
            previous = cache.get(key)
            if not refresh and previous and monotonic()-previous[0] < CACHE_TTL:
                return format_answer(previous[1], previous[2], start, end, now, group)
            entities = list(all_entities if group == "all" else groups.get(group, ()))
            if not entities:
                return ("Es sind keine Kalender konfiguriert." if group == "all"
                        else "Für diese Kalendergruppe ist kein Kalender konfiguriert.")
            async def fetch(entity):
                state = hass.states.get(entity)
                if state is None or state.state in ("unknown","unavailable"):
                    return [], True
                try:
                    result = await asyncio.wait_for(hass.services.async_call(
                        "calendar","get_events",{"entity_id":entity,
                        "start_date_time":start.isoformat(),"end_date_time":end.isoformat()},
                        blocking=True,return_response=True), timeout=12)
                    raw = result[entity]["events"]
                    if not isinstance(raw,list):
                        return [],True
                    return [dict(e, _source=entity) for e in raw],False
                except Exception:
                    return [],True
            responses = await asyncio.gather(*(fetch(e) for e in entities))
            answer = format_answer([e for items,_ in responses for e in items],
                                   any(f for _,f in responses),start,end,now,group)
            for k in list(cache):
                if monotonic()-cache[k][0] >= CACHE_TTL:
                    del cache[k]
            cache[key] = (monotonic(), [e for items,_ in responses for e in items], any(f for _,f in responses))
            return answer

    class CalendarIntent(intent.IntentHandler):
        def __init__(self,name,spec):
            self.intent_type=name
            self.spec=spec
        async def async_handle(self,request):
            response=request.create_response()
            response.async_set_speech(await resolve(self.spec))
            return response

    for name, spec in QUESTIONS.items():
        intent.async_register(hass, CalendarIntent(name, spec))

    async def refresh(_):
        for name in ("DiwieCalendarToday","DiwieCalendarTomorrow","DiwieCalendarWeek","DiwieCalendarNextDays"):
            await resolve(QUESTIONS[name],True)
    previous = hass.data.get("diwie_ai_broker_calendar_unsub")
    if callable(previous):
        previous()
    hass.data["diwie_ai_broker_calendar_unsub"] = async_track_time_interval(
        hass, refresh, timedelta(minutes=4))
