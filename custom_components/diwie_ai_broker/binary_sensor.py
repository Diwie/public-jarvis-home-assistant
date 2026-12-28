"""Connection status of the Jarvis broker listener."""
from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([JarvisConnectionSensor(entry.runtime_data, entry)])


class JarvisConnectionSensor(CoordinatorEntity, BinarySensorEntity):
    _attr_has_entity_name = True
    _attr_name = "KI Verbindung"
    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        identity = entry.data["instance_id"]
        self._attr_unique_id = f"{identity}_jarvis_connection"
        self._attr_device_info = DeviceInfo(
            identifiers={("diwie_ai_broker", identity)},
            name=entry.title,
            manufacturer="Diwie",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def is_on(self):
        return bool(self.coordinator.data and self.coordinator.data.get("connected"))
