"""Multi-room isolation test with minimal fake Home Assistant dependencies.

This tests room behavior offline; real HA config entry/runtime testing is separate.
"""

from __future__ import annotations

import asyncio
import importlib
import sys
import types
from pathlib import Path


class DummyServices:
    def __init__(self):
        self.calls = []

    def has_service(self, domain, action):
        return True

    async def async_call(self, domain, action, data, blocking=True):
        self.calls.append((domain, action, data))
        await asyncio.sleep(0)


class DummyStates:
    def get(self, entity):
        return None


class DummyHass:
    def __init__(self):
        self.services = DummyServices()
        self.states = DummyStates()


def _room_type():
    """Isolate CHaRM pure room behavior without installing HA in CI."""
    root = Path(__file__).resolve().parents[1] / "custom_components" / "charm"
    package_name = "charm_offline_multiroom"
    pkg = types.ModuleType(package_name)
    pkg.__path__ = [str(root)]
    sys.modules[package_name] = pkg

    home = types.ModuleType("homeassistant")
    home.__path__ = []
    core = types.ModuleType("homeassistant.core")
    core.HomeAssistant = DummyHass
    errors = types.ModuleType("homeassistant.exceptions")
    errors.HomeAssistantError = type("HomeAssistantError", (Exception,), {})
    sys.modules["homeassistant"] = home
    sys.modules["homeassistant.core"] = core
    sys.modules["homeassistant.exceptions"] = errors

    fake_channels = types.ModuleType(package_name + ".channels")

    class FakeChannelsClient:
        def __init__(self, room):
            self.room = room

        async def tune(self, number):
            await asyncio.sleep(0.02)
            return (
                "verified_channel"
                if self.room.streamer_type == "android_tv"
                else "playback_confirmed_channel_unverified"
            )

    fake_channels.ChannelsClient = FakeChannelsClient
    sys.modules[package_name + ".channels"] = fake_channels
    return importlib.import_module(package_name + ".room").CharmRoom


def test_two_rooms_are_completely_independent():
    CharmRoom = _room_type()
    hass = DummyHass()
    apple = CharmRoom(hass, "family_room", "entry_a", {
        "name": "Family Room",
        "streamer_type": "apple_tv",
        "streamer_media": "media_player.family_atv",
        "streamer_remote": "remote.family_atv",
        "favorites": "CBS|2.1",
    })
    android = CharmRoom(hass, "kitchen", "entry_b", {
        "name": "Kitchen",
        "streamer_type": "android_tv",
        "streamer_media": "media_player.kitchen_android",
        "streamer_remote": "remote.kitchen_android",
        "favorites": "ESPN|9068",
    })

    asyncio.run(_run_both(apple, android))

    assert apple.last_channel == "2.1"
    assert android.last_channel == "6073"
    assert apple.tune_status == "playback_confirmed_channel_unverified"
    assert android.tune_status == "verified_channel"
    assert apple.favorites == [{"name": "CBS", "number": "2.1"}]
    assert android.favorites == [{"name": "ESPN", "number": "9068"}]
    assert apple._tune_lock is not android._tune_lock

    ids = [
        call[2].get("entity_id")
        for call in hass.services.calls
        if call[0] == "remote"
    ]
    assert "remote.family_atv" in ids
    assert "remote.kitchen_android" in ids


async def _run_both(a, b):
    await asyncio.gather(a.async_tune("2.1"), b.async_tune("6073"))


def test_watch_uses_default_channel_without_previous_tune():
    CharmRoom = _room_type()
    hass = DummyHass()
    room = CharmRoom(hass, "other_bedroom", "entry_c", {
        "name": "Other Bedroom",
        "streamer_type": "apple_tv",
        "streamer_media": "media_player.other_atv",
        "streamer_remote": "remote.other_atv",
        "default_channel": "5.1",
    })
    asyncio.run(room.async_watch())
    assert room.last_channel == "5.1"
