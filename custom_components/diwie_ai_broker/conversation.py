"""Optional Assist conversation agent backed by the local Jarvis endpoint."""
import aiohttp
from homeassistant.components import conversation
from homeassistant.const import MATCH_ALL
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo

from .jarvis import JarvisError, ask_question, speech_for_error


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([JarvisConversationEntity(hass, entry)])


class JarvisConversationEntity(conversation.ConversationEntity):
    _attr_has_entity_name = True
    _attr_name = None

    def __init__(self, hass, entry):
        self.hass = hass
        self.settings = entry.data
        identity = self.settings["instance_id"]
        self._attr_unique_id = f"{identity}_jarvis_conversation"
        self._attr_device_info = DeviceInfo(
            identifiers={("diwie_ai_broker", identity)},
            name=entry.title,
            manufacturer="Diwie",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def supported_languages(self):
        return MATCH_ALL

    async def _async_handle_message(self, user_input, chat_log):
        s = self.settings
        try:
            answer = await ask_question(
                async_get_clientsession(self.hass),
                s["host"], s["port"], s["token"], s["fingerprint"],
                s["instance_id"], user_input.text,
            )
        except (PermissionError, JarvisError, TimeoutError, aiohttp.ClientError,
                OSError, ValueError, KeyError, TypeError) as err:
            answer = speech_for_error(err)
        chat_log.async_add_assistant_content_without_tools(
            conversation.AssistantContent(
                agent_id=user_input.agent_id, content=answer
            )
        )
        return conversation.async_get_result_from_chat_log(user_input, chat_log)
