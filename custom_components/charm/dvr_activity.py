"""Read-only household activity, independent of remote commands."""
import asyncio
import ipaddress
import re
import time
from datetime import timedelta

from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store

from .dvr_catalog import server_url
from .const import DOMAIN


def parse_activity(activity):
    clients = {}
    for key, value in activity.items():
        if not isinstance(value, str):
            continue
        match = re.match(r"^Watching ch([0-9]+(?:\.[0-9]+)?) (.*?) from (.*?):(?: |$)", value)
        if not match or not key.startswith("6-stream-"):
            continue
        number, station, name = match.groups()
        marker = "-" + number + "-"
        if marker not in key:
            continue
        try:
            ip = str(ipaddress.ip_address(key.rsplit(marker, 1)[1]))
        except ValueError:
            continue
        identity = name + " | " + ip
        client = clients.setdefault(identity, {"id": identity, "name": name, "ip": ip, "streams": []})
        if not any(s["number"] == number for s in client["streams"]):
            client["streams"].append({"number": number, "station": station})
    return clients


class DvrActivity:
    def __init__(self, hass):
        self.hass = hass
        self.store = Store(hass, 1, "charm_dvr_activity")
        self.known = {}
        self.active = {}
        self.host = ""
        self.last = 0
        self.busy = False
        self.status = "Waiting for DVR"
        self.stop = None

    async def start(self):
        saved = await self.store.async_load() or {}
        self.host = saved.get("host", "")
        self.known = saved.get("clients", {})
        self.stop = async_track_time_interval(self.hass, self.refresh, timedelta(seconds=5))

    def close(self):
        if self.stop:
            self.stop()
        self.active = {}
        self.last = 0

    async def refresh(self, _now=None):
        if self.busy:
            return
        data = self.hass.data[DOMAIN]
        host = (data.get("household") or {}).get("dvr_host", "")
        if not host:
            self.active = {}
            self.last = 0
            return
        self.busy = True
        try:
            if host != self.host:
                self.host, self.known, self.active = host, {}, {}
                self.last = 0
            async with asyncio.timeout(4):
                async with async_get_clientsession(self.hass).get(server_url(host) + "/dvr", allow_redirects=False) as response:
                    response.raise_for_status()
                    payload = await response.json(content_type=None)
            active = parse_activity(payload["activity"])
            if (data.get("household") or {}).get("dvr_host") != host:
                return
            self.active = active
            self.last = time.monotonic()
            self.status = "Connected"
            known = {**self.known, **{k: {a: v[a] for a in ("id", "name", "ip")} for k, v in active.items()}}
            if known != self.known:
                self.known = known
                await self.store.async_save({"host": host, "clients": known})
        except Exception:
            self.active = {}
            self.last = 0
            self.status = "Activity unavailable"
        finally:
            self.busy = False

    def choices(self, settings):
        return list(self.known.values()) if settings.get("dvr_host") == self.host else []

    def mapping(self, room, settings):
        selected = settings.get("dvr_client_mapping", {}).get(room.room_id, "auto")
        if selected != "auto":
            return selected
        ip = room.config.get("channels_ip", "")
        # Apple TV config entries often expose the host address.
        if not ip:
            from homeassistant.helpers import entity_registry as er
            entity = er.async_get(self.hass).async_get(room.config.get("streamer_media", ""))
            entry = self.hass.config_entries.async_get_entry(entity.config_entry_id) if entity and entity.config_entry_id else None
            if entry:
                ip = entry.data.get("host", "")
        matches = [c["id"] for c in self.choices(settings) if ip and c["ip"] == ip]
        return matches[0] if len(matches) == 1 else "auto"

    def streams(self, room, settings):
        if self.host != settings.get("dvr_host") or time.monotonic() - self.last > 12:
            return []
        identity = self.mapping(room, settings)
        if identity in ("auto", "none"):
            return []
        rooms = self.hass.data[DOMAIN]["rooms"].values()
        if sum(self.mapping(r, settings) == identity for r in rooms) != 1:
            return []
        return self.active.get(identity, {}).get("streams", [])
