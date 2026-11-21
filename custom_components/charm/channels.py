"""Channels app transport using platform-specific, bounded live tuning.

Android local Channels client API is documented at port 57000.
Apple TV uses Channels tvOS deep links through the HA Apple TV media player.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any
from urllib.parse import quote

from aiohttp import ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_CHANNELS_APP,
    CONF_CHANNELS_IP,
    CONF_CHANNELS_SCHEME,
    CONF_STREAMER_MEDIA,
    CONF_STREAMER_REMOTE,
    STREAMER_ANDROID,
    STREAMER_APPLE,
)
from .favorites import channels_url, normalize_channel

_LOGGER = logging.getLogger(__name__)
CHANNELS_APP_IDS = frozenset({"com.getchannels.dvr", "com.getchannels.dvr.app", "com.getchannels.dvr.app.beta"})
MAX_ATTEMPTS = 2
VERIFY_READS = 7
APPLE_VERIFY_READS = 12
APPLE_RESUME_COOLDOWN_SECONDS = 3.0
APPLE_RESUME_LIMIT = 3
POLL_SECONDS = 1.5


def android_is_live(status: dict[str, Any], channel: str) -> bool:
    """Verify *actual* channel number plus live playback state."""
    obj = status.get("channel")
    actual = str(obj.get("number", "")) if isinstance(obj, dict) else ""
    return status.get("status") == "playing" and actual == channel


def apple_channels_active(attributes: dict[str, Any]) -> bool:
    """Check app ID/name, never trust generic playing from another app."""
    return (
        attributes.get("app_id") in CHANNELS_APP_IDS
        or str(attributes.get("app_name", "")).lower() in ("channels", "channels beta")
        or str(attributes.get("source", "")).lower() == "channels"
    )


class ChannelsClient:
    """Per-room playback adapter. No global state, so rooms are independent."""

    def __init__(self, room: Any) -> None:
        self.room = room

    async def _api(self, method: str, endpoint: str) -> dict[str, Any]:
        ip = self.room.config.get(CONF_CHANNELS_IP, "")
        if not ip:
            raise ValueError(
                "Android Channels requires the streaming device's private LAN IP in CHaRM room options"
            )
        session = async_get_clientsession(self.room.hass)
        url = f"{channels_url(ip)}/{endpoint}"
        try:
            async with session.request(
                method, url, timeout=ClientTimeout(total=5)
            ) as response:
                response.raise_for_status()
                if method == "GET":
                    result = await response.json(content_type=None)
                    if not isinstance(result, dict):
                        raise ValueError("Unexpected Channels status response")
                    return result
                return {}
        except (ClientError, asyncio.TimeoutError, ValueError) as err:
            raise RuntimeError(
                f"Channels Android API request failed ({method} {endpoint}): {err}"
            ) from err

    async def android_tune(self, channel: str) -> str:
        """Confirm requested LIVE channel in two consecutive API reads."""
        # Bring Channels to the foreground when HA exposes it as an app.
        # Android API also works in background, but users need to see the TV.
        media = self.room.config[CONF_STREAMER_MEDIA]
        state = self.room.hass.states.get(media)
        sources = state.attributes.get("source_list", []) if state else []
        if isinstance(sources, list) and "Channels" in sources:
            await self.room.call_optional(
                "media_player", "select_source", media, source="Channels"
            )
        app = str(self.room.config.get(CONF_CHANNELS_APP, "")).strip()
        if app:
            await self.room.call_optional(
                "remote", "turn_on", self.room.config[CONF_STREAMER_REMOTE],
                activity=app,
            )
        last_problem = "Channels did not report the requested live channel"
        for attempt in range(MAX_ATTEMPTS):
            try:
                await self._api("POST", "stop")
                await asyncio.sleep(0.7)
                await self._api("POST", f"play/channel/{quote(channel, safe='')}")
                stable = 0
                resumed = False
                for _ in range(VERIFY_READS):
                    await asyncio.sleep(POLL_SECONDS)
                    state = await self._api("GET", "status")
                    item = state.get("channel")
                    actual = str(item.get("number", "")) if isinstance(item, dict) else ""
                    if actual == channel and state.get("status") == "paused" and not resumed:
                        await self._api("POST", "resume")
                        resumed = True
                    stable = stable + 1 if android_is_live(state, channel) else 0
                    if stable >= 2:
                        return "verified_channel"
                    last_problem = f"status={state.get('status', 'unknown')}; channel={actual or '?'}"
            except (RuntimeError, ValueError) as err:
                last_problem = str(err)
                _LOGGER.debug(
                    "Android Channels tune attempt %d failed for room %s: %s",
                    attempt + 1, self.room.room_id, err,
                )
        raise RuntimeError(
            f"Cannot verify live channel {channel} on Android TV; {last_problem}"
        )

    async def apple_tune(self, channel: str) -> str:
        """Deep-link once; if paused, issue bounded non-toggle Play commands.

        Apple TV/HA can report delayed or stale play state while an HDMI/AVR
        chain powers up. A successful status here verifies only Channels app
        playback, never exact channel identity or the screen output.
        """
        media = self.room.config[CONF_STREAMER_MEDIA]
        remote = self.room.config[CONF_STREAMER_REMOTE]
        await self.room.call_optional("remote", "turn_on", remote)
        await self.room.call_optional("media_player", "turn_on", media)
        state = self.room.hass.states.get(media)
        source_list = state.attributes.get("source_list", []) if state else []
        scheme = self.room.config.get(CONF_CHANNELS_SCHEME, "channels")
        wanted_source = "Channels Beta" if scheme == "channels-beta" else "Channels"
        if isinstance(source_list, list) and wanted_source in source_list:
            await self.room.call_optional(
                "media_player", "select_source", media, source=wanted_source
            )

        # A single stop/deep-link avoids repeated channel changes caused
        # merely by a slowly stabilizing HDMI path.
        await self.room.call_optional("media_player", "media_stop", media)
        stopped_or_paused = False
        for _ in range(4):
            await asyncio.sleep(1)
            previous = self.room.hass.states.get(media)
            if previous and previous.state in ("idle", "paused", "standby", "on", "off"):
                stopped_or_paused = True
                break

        await self.room.call_required(
            "media_player", "play_media", media,
            media_content_type="url",
            media_content_id=f"{scheme}://play/channel/{channel}",
        )

        # Do not send play/pause TOGGLE: it might pause video that's
        # already playing. Use explicit Play (media_player, then remote).
        stable_playing = 0
        resume_attempts = 0
        last_resume_time = float("-inf")
        for _ in range(APPLE_VERIFY_READS):
            await asyncio.sleep(POLL_SECONDS)
            current = self.room.hass.states.get(media)
            if current is None or not apple_channels_active(current.attributes):
                stable_playing = 0
                continue
            if current.state == "playing":
                stable_playing += 1
                if stable_playing >= 2 and stopped_or_paused:
                    return "playback_confirmed_channel_unverified"
                continue

            stable_playing = 0
            if current.state != "paused":
                continue

            now = asyncio.get_running_loop().time()
            if (
                resume_attempts >= APPLE_RESUME_LIMIT
                or now - last_resume_time < APPLE_RESUME_COOLDOWN_SECONDS
            ):
                continue

            if resume_attempts < 2:
                await self.room.call_optional("media_player", "media_play", media)
            else:
                # Backup for Apple TV builds that don't honor the media
                # player Play action yet accept the remote's Play command.
                await self.room.call_optional(
                    "remote", "send_command", remote, command="play"
                )
            resume_attempts += 1
            last_resume_time = now
            _LOGGER.debug(
                "CHaRM Apple TV %s: playback remained paused; Play attempt %d",
                self.room.room_id, resume_attempts,
            )

        raise RuntimeError(
            f"Apple TV could not confirm Channels playing after a live link to "
            f"{channel}. Attempted up to {resume_attempts} Play commands. "
            "Exact channel and display output cannot be verified through the "
            "standard Home Assistant Apple TV integration."
        )

    async def tune(self, number: str) -> str:
        channel = normalize_channel(number)
        if self.room.streamer_type == STREAMER_APPLE:
            return await self.apple_tune(channel)
        if self.room.streamer_type == STREAMER_ANDROID:
            return await self.android_tune(channel)
        raise ValueError(f"Unsupported streamer {self.room.streamer_type}")

    async def guide(self) -> None:
        if self.room.streamer_type == STREAMER_APPLE:
            await self.room.call_required(
                "media_player", "play_media",
                self.room.config[CONF_STREAMER_MEDIA],
                media_content_type="url",
                media_content_id=f"{self.room.config.get(CONF_CHANNELS_SCHEME, 'channels')}://navigate/Guide",
            )
        else:
            await self._api("POST", "navigate/Guide")
