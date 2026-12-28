"""Native Assist weather intents, independent of the broker availability."""
from homeassistant.helpers import intent
from .weather_resolver import resolve_weather

INTENTS = {
    "DiwieWeatherToday": "weather.today",
    "DiwieWeatherTomorrow": "weather.tomorrow",
    "DiwieRainToday": "weather.rain.today",
    "DiwieRainTomorrow": "weather.rain.tomorrow",
    "DiwieTemperatureToday": "weather.temperature.today",
    "DiwieTemperatureTomorrow": "weather.temperature.tomorrow",
    "DiwieUmbrellaToday": "weather.umbrella.today",
    "DiwieUmbrellaTomorrow": "weather.umbrella.tomorrow",
}

class WeatherIntent(intent.IntentHandler):
    def __init__(self, hass, intent_type, key, entity_id, instance_id):
        self.hass = hass
        self.intent_type = intent_type
        self.key = key
        self.entity_id = entity_id
        self.instance_id = instance_id

    async def async_handle(self, request):
        entries = self.hass.config_entries.async_entries("diwie_ai_broker")
        broker = next((entry for entry in entries if entry.data.get("instance_id") == self.instance_id
                       and not entry.disabled_by), None) if self.instance_id else None
        entity_id = self.entity_id
        if not entity_id:
            entities = sorted(self.hass.states.async_entity_ids("weather"))
            entity_id = entities[0] if entities else ""
        if not entity_id:
            text = "Es ist keine Wetterentität konfiguriert."
        else:
            text = await resolve_weather(self.hass, self.key, entity_id, broker)
        response = request.create_response()
        response.async_set_speech(text)
        return response

def register_weather_intents(hass, entity_id=None, instance_id=None):
    for name, key in INTENTS.items():
        intent.async_register(hass, WeatherIntent(hass, name, key, entity_id, instance_id))
