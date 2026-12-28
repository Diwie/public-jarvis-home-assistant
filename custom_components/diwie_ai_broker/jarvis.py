"""Pinned HTTPS client for the opt-in Jarvis question endpoint."""
import asyncio
import json
import unicodedata
from uuid import UUID

import aiohttp

from .api import validate_credentials, validate_endpoint

REQUEST_TIMEOUT = 65
MAX_RESPONSE_BYTES = 65536
MAX_QUESTION_CHARS = 2000
MAX_QUESTION_BYTES = 6000
MAX_ANSWER_CHARS = 8192


class JarvisError(Exception):
    """Expected failure of the optional Jarvis answer service."""


class JarvisRateLimited(JarvisError):
    """The broker is busy or the rate limit was reached."""


class JarvisUnavailable(JarvisError):
    """The broker or the bound local model is not available."""


class JarvisTimeout(JarvisError):
    """The broker did not answer in time."""


def validate_question(text):
    if not isinstance(text, str):
        raise ValueError("Invalid question")
    text = text.strip()
    if not 1 <= len(text) <= MAX_QUESTION_CHARS:
        raise ValueError("Invalid question length")
    if len(text.encode("utf-8")) > MAX_QUESTION_BYTES:
        raise ValueError("Question too large")
    if any(unicodedata.category(ch) == "Cc" for ch in text):
        raise ValueError("Invalid question characters")
    return text


def parse_answer(payload, instance_id):
    if not isinstance(payload, dict):
        raise ValueError("Invalid answer")
    try:
        matching_id = str(UUID(payload["instanceId"])) == str(UUID(instance_id))
    except (KeyError, TypeError, ValueError, AttributeError):
        raise ValueError("Invalid broker identity") from None
    if not matching_id:
        raise ValueError("Broker identity mismatch")
    version = payload.get("version")
    if type(version) is not int or version != 1:
        raise ValueError("Unsupported answer version")
    model = payload.get("model")
    answer = payload.get("answer")
    if not isinstance(model, str) or not 1 <= len(model) <= 200:
        raise ValueError("Invalid model")
    if not isinstance(answer, str):
        raise ValueError("Invalid answer")
    answer = answer.strip()
    if not 1 <= len(answer) <= MAX_ANSWER_CHARS:
        raise ValueError("Invalid answer length")
    if any(unicodedata.category(ch) == "Cc" and ch not in "\n\r\t" for ch in answer):
        raise ValueError("Invalid answer characters")
    return answer


async def ask_question(session, host, port, token, fingerprint, instance_id, question):
    host, port = validate_endpoint(host, port)
    token, fingerprint = validate_credentials(token, fingerprint)
    try:
        expected_id = str(UUID(instance_id))
    except (TypeError, ValueError, AttributeError):
        raise ValueError("Invalid broker identity") from None
    question = validate_question(question)
    async with asyncio.timeout(REQUEST_TIMEOUT):
        async with session.post(
            f"https://{host}:{port}/api/v1/jarvis/ask",
            ssl=aiohttp.Fingerprint(bytes.fromhex(fingerprint)),
            headers={"Authorization": "Bearer " + token},
            json={"question": question},
            allow_redirects=False,
        ) as response:
            if response.status == 403:
                raise PermissionError("Broker denied access")
            if response.status == 429:
                raise JarvisRateLimited("Broker busy or rate limited")
            if response.status == 503:
                raise JarvisUnavailable("Broker model unavailable")
            if response.status == 504:
                raise JarvisTimeout("Broker timed out")
            if response.status == 400:
                raise JarvisError("Broker rejected question")
            response.raise_for_status()
            if response.status != 200:
                raise ValueError("Unexpected answer status")
            if response.content_type != "application/json":
                raise ValueError("Unexpected answer format")
            data = bytearray()
            async for chunk in response.content.iter_chunked(4096):
                data.extend(chunk)
                if len(data) > MAX_RESPONSE_BYTES:
                    raise ValueError("Answer response too large")
            try:
                payload = json.loads(bytes(data).decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                raise ValueError("Invalid answer JSON") from None
            return parse_answer(payload, expected_id)


def speech_for_error(error):
    if isinstance(error, PermissionError):
        return "Die Verbindung zum lokalen Wissensdienst wurde abgelehnt."
    if isinstance(error, JarvisRateLimited):
        return "Zu viele Fragen gleichzeitig. Bitte warte einen Moment."
    if isinstance(error, (JarvisTimeout, TimeoutError)):
        return "Das dauert gerade zu lange. Bitte versuche es später noch einmal."
    if isinstance(error, (JarvisUnavailable, JarvisError, aiohttp.ClientError, OSError, ValueError, KeyError, TypeError)):
        return "Der lokale Wissensdienst ist gerade nicht erreichbar."
    return "Das kann ich gerade nicht beantworten."
