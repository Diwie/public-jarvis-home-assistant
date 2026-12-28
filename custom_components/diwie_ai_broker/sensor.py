"""Read-only diagnostic entities for the authenticated broker."""
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass, SensorEntityDescription
from homeassistant.const import EntityCategory, UnitOfTime
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.helpers.device_registry import DeviceInfo, DeviceEntryType

DESCRIPTIONS = (
    SensorEntityDescription(key="cache_status", name="Cache status", translation_key="cache_status", entity_category=EntityCategory.DIAGNOSTIC),
    SensorEntityDescription(key="valid_answers", name="Valid answers", translation_key="valid_answers", entity_category=EntityCategory.DIAGNOSTIC),
    SensorEntityDescription(key="last_successful_refresh", name="Last successful refresh", translation_key="last_successful_refresh", device_class=SensorDeviceClass.TIMESTAMP, entity_category=EntityCategory.DIAGNOSTIC),
    SensorEntityDescription(key="latency_ms", name="Status latency", translation_key="latency_ms", native_unit_of_measurement=UnitOfTime.MILLISECONDS, device_class=SensorDeviceClass.DURATION, entity_category=EntityCategory.DIAGNOSTIC),
)

async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(BrokerSensor(entry.runtime_data, entry, desc) for desc in DESCRIPTIONS)

class BrokerSensor(CoordinatorEntity, SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, description):
        super().__init__(coordinator)
        self.entity_description = description
        identity = entry.data["instance_id"]
        self._attr_unique_id = f"{identity}_{description.key}"
        self._attr_device_info = DeviceInfo(identifiers={("diwie_ai_broker", identity)},
            name=entry.title, manufacturer="Diwie", entry_type=DeviceEntryType.SERVICE)

    @property
    def native_value(self):
        return self.coordinator.data.get(self.entity_description.key) if self.coordinator.data else None
