"""Poll the authenticated broker status without running inference."""
from datetime import timedelta
import logging
import aiohttp
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .api import fetch_jarvis_status, fetch_status

class BrokerCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, logging.getLogger(__name__), name="Diwie AI Broker",
                         config_entry=entry, update_interval=timedelta(seconds=30))
        self.settings = entry.data

    async def _async_update_data(self):
        s = self.settings
        try:
            return await fetch_status(async_get_clientsession(self.hass), s["host"], s["port"],
                                      s["token"], s["fingerprint"], s["instance_id"])
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError, KeyError, TypeError):
            raise UpdateFailed("Broker status unavailable") from None


class JarvisStatusCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry):
        super().__init__(hass, logging.getLogger(__name__), name="Diwie AI Broker Jarvis",
                         config_entry=entry, update_interval=timedelta(seconds=30))
        self.settings = entry.data

    async def _async_update_data(self):
        s = self.settings
        try:
            return await fetch_jarvis_status(async_get_clientsession(self.hass), s["host"], s["port"],
                                             s["token"], s["fingerprint"], s["instance_id"])
        except (aiohttp.ClientError, TimeoutError, OSError, ValueError, KeyError, TypeError):
            raise UpdateFailed("Jarvis broker unavailable") from None
