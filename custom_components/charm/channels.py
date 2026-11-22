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

from aiohttp import ClientConnectorError, ClientError, ClientTimeout
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_APPLE_POST_TUNE_GUARD_SECONDS,
    CONF_ANDROID_ADB_MEDIA,
    CONF_CHANNELS_APP,
    CONF_CHANNELS_IP,
    CONF_CHANNELS_SCHEME,
    CONF_STREAMER_MEDIA,
    CONF_STREAMER_REMOTE,
    STREAMER_ANDROID,
    STREAMER_INTEGRATED,
    REMOTE_BRAVIA,
    STREAMER_APPLE,
)
from .favorites import channels_url, normalize_channel
from .playback_guard import ApplePlaybackGuard

_LOGGER = logging.getLogger(__name__)
CHANNELS_APP_IDS = frozenset({"com.getchannels.dvr", "com.getchannels.dvr.app", "com.getchannels.dvr.app.beta"})
MAX_ATTEMPTS = 2
VERIFY_READS = 7
APPLE_VERIFY_BASE_SECONDS = 18.0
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
        except ClientConnectorError as err:
            raise RuntimeError(
                f"No Channels app API is listening at {ip}:57000. "
                "Open the Channels app on this TV first, verify the TV IP, "
                f"then check {channels_url(ip)}/status from your LAN."
            ) from err
        except (ClientError, asyncio.TimeoutError, ValueError) as err:
            raise RuntimeError(
                f"Channels Android API request failed ({method} {endpoint}): {err}"
            ) from err

    async def ensure_android_foreground(self) -> None:
        """Foreground Channels on Android, verifying app identity when available.

        A successful Channels API response does not prove Channels is visible.
        This routine is shared by live tune and Guide navigation.
        """
        # The Android TV Remote integration normally launches package IDs
        # through Google's market://launch mechanism. Recent Play Store
        # versions can reject it and disconnect the remote temporarily.
        # If Channels is ALREADY the foreground app, do not launch again:
        # just use its independently reachable local API.
        media = self.room.config[CONF_STREAMER_MEDIA]
        remote = self.room.config[CONF_STREAMER_REMOTE]
        state_media = self.room.hass.states.get(media)
        state_remote = self.room.hass.states.get(remote)
        current_ids = tuple(
            str(value) for value in (
                state_media.attributes.get("app_id") if state_media else None,
                state_media.attributes.get("app_name") if state_media else None,
                state_media.attributes.get("source") if state_media else None,
                state_remote.attributes.get("current_activity") if state_remote else None,
            )
            if value is not None
        )
        channels_foreground = (
            any(value in CHANNELS_APP_IDS for value in current_ids)
            or any(value.casefold() in ("channels", "channels beta") for value in current_ids)
        )

        if not channels_foreground:
            adb_entity = self.room.config.get(CONF_ANDROID_ADB_MEDIA)
            if not adb_entity:
                # A successful Channels HTTP response does not imply that
                # Android has brought Channels to the display foreground.
                # Do not falsely report "verified live" while another app
                # could still be showing on the television.
                raise RuntimeError(
                    "Channels is not the foreground app on this Android TV. "
                    "Open Channels on the TV first, or configure an optional "
                    "Android Debug Bridge launcher remote in this CHaRM room "
                    "for reliable automatic app launching."
                )
            await self.room.async_launch_app("Channels")
            # Allow Android activity manager and HA state to catch up.
            await asyncio.sleep(1.25)
            updated = self.room.hass.states.get(remote)
            activity = str(
                updated.attributes.get("current_activity", "")
                if updated else ""
            )
            if activity and activity not in CHANNELS_APP_IDS:
                # Some hardware reports launcher briefly during app startup.
                for _ in range(4):
                    await asyncio.sleep(0.75)
                    updated = self.room.hass.states.get(remote)
                    activity = str(
                        updated.attributes.get("current_activity", "")
                        if updated else ""
                    )
                    if activity in CHANNELS_APP_IDS:
                        break
                if activity and activity not in CHANNELS_APP_IDS:
                    raise RuntimeError(
                        "ADB launch requested but the TV still reports "
                        f"foreground app {activity!r}; live tune was not "
                        "sent to a background Channels app."
                    )

    async def android_tune(self, channel: str) -> str:
        """Confirm requested LIVE channel in two consecutive API reads."""
        await self.ensure_android_foreground()
        # API preflight is read-only. Never call stop unless we can actually
        # reach a Channels app listener. App startup may take a few seconds.
        last_problem = "Channels client API unavailable"
        api_ready = False
        for _ in range(5):
            try:
                await self._api("GET", "status")
                api_ready = True
                break
            except RuntimeError as err:
                last_problem = str(err)
                await asyncio.sleep(1)
        if not api_ready:
            raise RuntimeError(last_problem)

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

        # Keep watching AFTER Channels initially plays. Some HDMI/CEC AVR
        # handshakes interrupt playback several seconds later. Never let a
        # transient playing state declare success before the per-room guard
        # window expires.
        monitor = float(
            self.room.config.get(CONF_APPLE_POST_TUNE_GUARD_SECONDS, 0)
        )
        monitor = max(0.0, min(30.0, monitor))
        guard = ApplePlaybackGuard(monitor_seconds=monitor)
        loop = asyncio.get_running_loop()
        deadline = loop.time() + APPLE_VERIFY_BASE_SECONDS + monitor + 16

        while loop.time() < deadline:
            await asyncio.sleep(POLL_SECONDS)
            state = self.room.hass.states.get(media)
            is_channels = bool(
                state is not None and apple_channels_active(state.attributes)
            )
            observed = state.state if state else "unknown"
            decision = guard.observe(
                observed, now=loop.time(), channels_active=is_channels
            )
            if decision == "success" and stopped_or_paused:
                return "playback_confirmed_channel_unverified"
            if decision != "resume":
                continue

            # One explicit Play at a time, ONLY after two separate paused
            # observations. The HA integration maps media_play to play(), but
            # some Apple TV setups behave as if a hardware Play is a toggle.
            # Therefore we never call it while HA reports playing.
            await self.room.call_optional("media_player", "media_play", media)
            _LOGGER.debug(
                "CHaRM Apple TV room %s: paused during tune; guarded Play %s",
                self.room.room_id, guard.resume_count,
            )

        raise RuntimeError(
            f"Apple TV did not remain in Channels playback for channel "
            f"{channel}. Recovery Play attempts: {guard.resume_count}. "
            "The HDMI/CEC transition may have interrupted playback, or "
            "Apple TV playback state may be stale. Exact channel and on-screen "
            "video cannot be proven through standard Home Assistant state."
        )

    async def tune(self, number: str) -> str:
        channel = normalize_channel(number)
        if self.room.streamer_type == STREAMER_APPLE:
            return await self.apple_tune(channel)
        if self.room.streamer_type in (STREAMER_ANDROID, STREAMER_INTEGRATED):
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
            await self.ensure_android_foreground()
            await self._api("POST", "navigate/Guide")
