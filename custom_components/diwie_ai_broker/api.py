"""Pinned HTTPS client. The fingerprint must be obtained independently of discovery."""
import asyncio
import ipaddress
import re
from uuid import UUID

import aiohttp

def validate_endpoint(host, port):
    host = host.strip().rstrip(".").lower()
    if not 1024 <= int(port) <= 65535:
        raise ValueError("Invalid port")
    try:
        address = ipaddress.IPv4Address(host)
    except ipaddress.AddressValueError:
        if not re.fullmatch(r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.local", host):
            raise ValueError("Expected a local hostname or private IPv4 address")
    else:
        if not any(address in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
            raise ValueError("Expected private IPv4")
    return host, int(port)

def validate_credentials(token, fingerprint):
    if not 43 <= len(token) <= 512 or not token.isascii() or any(c.isspace() or not c.isprintable() for c in token):
        raise ValueError("Invalid token")
    fingerprint = fingerprint.replace(":", "").strip().lower()
    if not re.fullmatch(r"[0-9a-f]{64}", fingerprint):
        raise ValueError("Expected SHA-256 certificate fingerprint")
    return token, fingerprint

async def _fetch_json(session, host, port, token, fingerprint, path):
    host, port = validate_endpoint(host, port)
    token, fingerprint = validate_credentials(token, fingerprint)
    # aiohttp checks the peer certificate fingerprint before sending HTTP data.
    # This is explicit certificate pinning, not trust in a discovered certificate.
    async with asyncio.timeout(10):
        async with session.get(
            f"https://{host}:{port}{path}",
            ssl=aiohttp.Fingerprint(bytes.fromhex(fingerprint)),
            headers={"Authorization": "Bearer " + token},
            allow_redirects=False,
        ) as response:
            if response.status == 403:
                raise PermissionError("Broker denied access")
            response.raise_for_status()
            if response.status != 200:
                raise ValueError("Unexpected identity status")
            if response.content_type != "application/json":
                raise ValueError("Unexpected identity format")
            data = bytearray()
            async for chunk in response.content.iter_chunked(1024):
                data.extend(chunk)
                if len(data) > 4096:
                    raise ValueError("Identity response too large")
            import json
            identity = json.loads(data)
            if not isinstance(identity, dict):
                raise ValueError("Invalid identity")
            return identity

SUPPORTED_CAPABILITIES = ("prepared-weather", "jarvis-ai")

def validate_identity(identity):
    if not isinstance(identity, dict):
        raise ValueError("Invalid identity")
    broker_id = UUID(identity["instanceId"])
    if (not broker_id.int or type(identity.get("version")) is not int
            or identity["version"] != 1):
        raise ValueError("Unsupported broker")
    raw = identity.get("capabilities")
    if not isinstance(raw, list) or not raw or any(not isinstance(c, str) for c in raw):
        raise ValueError("Invalid capabilities")
    capabilities = tuple(sorted({c for c in raw if c in SUPPORTED_CAPABILITIES}))
    if not capabilities:
        raise ValueError("Unsupported broker")
    return str(broker_id), capabilities

async def fetch_identity_info(session, host, port, token, fingerprint):
    return validate_identity(await _fetch_json(session, host, port, token, fingerprint, "/api/v1/identity"))


async def fetch_jarvis_status(session, host, port, token, fingerprint, instance_id):
    broker_id, capabilities = await fetch_identity_info(session, host, port, token, fingerprint)
    if broker_id != str(UUID(instance_id)) or "jarvis-ai" not in capabilities:
        raise ValueError("Broker identity mismatch")
    return {"connected": True}

async def fetch_identity(session, host, port, token, fingerprint):
    broker_id, capabilities = await fetch_identity_info(session, host, port, token, fingerprint)
    if "prepared-weather" not in capabilities:
        raise ValueError("Unsupported broker")
    return broker_id

async def fetch_status(session, host, port, token, fingerprint, instance_id):
    from datetime import datetime
    from time import monotonic
    start = monotonic()
    data = await _fetch_json(session, host, port, token, fingerprint, "/api/v1/status")
    if UUID(data["instanceId"]) != UUID(instance_id) or type(data.get("version")) is not int or data["version"] != 1:
        raise ValueError("Broker identity or version mismatch")
    count = data["validAnswers"]
    state = data["cacheStatus"]
    success = data["lastRefreshSucceeded"]
    if type(count) is not int or not 0 <= count <= 6 or state not in ("available", "expired_or_empty", "unavailable") or (count > 0) != (state == "available"):
        raise ValueError("Invalid cache status")
    if success is not None and type(success) is not bool:
        raise ValueError("Invalid refresh status")
    def parse_date(value):
        if value is None:
            return None
        dt = datetime.fromisoformat(value)
        if dt.tzinfo is None or dt.utcoffset() is None:
            raise ValueError("Timestamp must include timezone")
        return dt
    return {
        "version": 1,
        "valid_answers": count,
        "cache_status": state,
        "last_refresh_succeeded": success,
        "last_successful_refresh": parse_date(data["lastSuccessfulRefresh"]),
        "latest_prepared_at": parse_date(data["latestPreparedAt"]),
        "latency_ms": round((monotonic() - start) * 1000, 1),
    }