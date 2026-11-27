"""Read-only Channels DVR catalog, with explicit refresh and cached metadata."""
from __future__ import annotations

import asyncio
import ipaddress
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .favorites import normalize_channel


def server_url(host):
    host = str(host or "").strip()
    if not host:
        raise ValueError("Configure the household DVR server first.")
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        if not re.fullmatch(r"[A-Za-z0-9](?:[A-Za-z0-9.-]{0,251}[A-Za-z0-9])?", host):
            raise ValueError("Enter a LAN hostname or IP, without a URL or port.")
        return f"http://{host}:8089"
    if not ip.is_private or ip.is_loopback or ip.is_unspecified or ip.is_multicast:
        raise ValueError("Use a private LAN DVR address.")
    return f"http://[{ip}]:8089" if ip.version == 6 else f"http://{ip}:8089"


def safe_logo(value):
    if not isinstance(value, str):
        return ""
    try:
        u = urlsplit(value)
        if u.scheme == "https" and u.hostname == "tmsimg.fancybits.co" and not u.username and not u.password and u.port in (None, 443):
            return value
    except ValueError:
        pass
    return ""


def build_catalog(raw, guide, collections):
    """Guide numbers are the actual client tune targets, not source IDs."""
    if not isinstance(raw, list) or not isinstance(guide, dict) or not isinstance(collections, list):
        raise ValueError("Unexpected DVR catalog response.")
    by_source = {(str(c.get("source_id", "")), str(c.get("id", "")), str(c.get("number", ""))): c
                 for c in raw if isinstance(c, dict)}
    channels = []
    for number, item in guide.items():
        if not isinstance(item, dict) or item.get("Hidden") or item.get("DRM"):
            continue
        try:
            number = normalize_channel(number)
        except ValueError:
            continue
        channel_id = str(item.get("ChannelID") or item.get("ID") or number)
        source = str(item.get("DeviceID") or "")
        original = by_source.get((source, channel_id, number), {})
        channels.append({
            "number": number, "id": channel_id,
            "name": str(item.get("Name") or original.get("name") or number),
            "call_sign": str(item.get("CallSign") or ""),
            "source": str(original.get("source_name") or source),
            "logo": safe_logo(item.get("Image") or original.get("logo_url")),
            "favorite": bool(item.get("Favorite") or original.get("favorited")),
        })
    channels.sort(key=lambda c: tuple(int(part) for part in c["number"].split(".")))
    by_id = {}
    for c in channels:
        by_id.setdefault(c["id"], []).append(c["number"])
    groups = []
    for item in collections:
        if not isinstance(item, dict):
            continue
        members = []
        unresolved = 0
        for member in item.get("items") or []:
            choices = by_id.get(str(member), [])
            if len(choices) == 1:
                members.extend(choices)
            else:
                unresolved += 1
        groups.append({"id": str(item.get("slug")), "name": str(item.get("name", "")),
                       "numbers": list(dict.fromkeys(members)), "unresolved": unresolved,
                       "dynamic": bool(item.get("categories") or item.get("genres") or item.get("tags"))})
    return {"channels": channels, "collections": groups}


class DvrCatalog:
    def __init__(self, hass):
        self.hass = hass
        self.store = Store(hass, 1, "charm_dvr_catalog")
        self.cache = {}
        self.host = ""
        self.lock = asyncio.Lock()
        self.status = "Not connected"
        self.last_refresh = ""

    async def async_load(self):
        saved = await self.store.async_load() or {}
        self.host = saved.get("host", "")
        self.cache = saved.get("catalog", {})
        self.last_refresh = saved.get("last_refresh", "")
        self.status = "Cached lineup" if self.cache else "Not connected"

    async def async_refresh(self, host):
        try:
            return await self._async_refresh(host)
        except Exception:
            self.status = "Connection failed — cached data retained"
            raise

    async def _async_refresh(self, host):
        base = server_url(host)
        async with self.lock:
            session = async_get_clientsession(self.hass)
            async def get(path):
                async with asyncio.timeout(15):
                    async with session.get(base + path, allow_redirects=False) as response:
                        response.raise_for_status()
                        return await response.json(content_type=None)
            raw, guide, collections = await asyncio.gather(
                get("/api/v1/channels"), get("/dvr/guide/channels"),
                get("/dvr/collections/channels"))
            catalog = build_catalog(raw, guide, collections)
            refreshed = datetime.now(timezone.utc).isoformat()
            await self.store.async_save({"host": host, "catalog": catalog, "last_refresh": refreshed})
            self.host, self.cache = host, catalog
            self.last_refresh = refreshed
            self.status = "Connected"
            return catalog

    def for_host(self, host):
        return self.cache if host and host == self.host else {}
