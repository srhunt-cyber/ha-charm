"""Android Channels slow-first-launch tests, completely offline.

Channels can accept HTTP /status before its guide and playback commands
are initialized. Verify patient retries on cold starts, without extending
the normal warm path, and never accept merely an empty guide/API response.
"""
from __future__ import annotations

import asyncio
import importlib
import sys
import types
from pathlib import Path
import pytest


def _module():
    root = Path(__file__).resolve().parents[1] / "custom_components" / "charm"
    name = "charm_offline_cold_start"
    pkg = types.ModuleType(name)
    pkg.__path__ = [str(root)]
    sys.modules[name] = pkg

    # CI does not install Home Assistant.
    hass = types.ModuleType("homeassistant")
    hass.__path__ = []
    helpers = types.ModuleType("homeassistant.helpers")
    helpers.__path__ = []
    client = types.ModuleType("homeassistant.helpers.aiohttp_client")
    client.async_get_clientsession = lambda hass: None
    for mod in (hass, helpers, client):
        sys.modules[mod.__name__] = mod

    # aiohttp is optional for these offline adapter tests.
    if "aiohttp" not in sys.modules:
        aiohttp = types.ModuleType("aiohttp")
        aiohttp.ClientConnectorError = type("ClientConnectorError", (Exception,), {})
        aiohttp.ClientError = type("ClientError", (Exception,), {})
        aiohttp.ClientTimeout = type(
            "ClientTimeout", (), {"__init__": lambda self, total=None: None}
        )
        sys.modules["aiohttp"] = aiohttp

    return importlib.import_module(name + ".channels")


class FakeRoom:
    def __init__(self):
        self.room_id = "bar"
        self.tune_detail = ""
        self.notified = 0

    def notify(self):
        self.notified += 1


def test_cold_retries_after_guide_initializes_while_warm_fails_fast(monkeypatch):
    channels = _module()

    async def skip_wait(_delay):
        return

    # We are testing retry count/verification logic, not wall-clock timing.
    monkeypatch.setattr(channels.asyncio, "sleep", skip_wait)

    async def scenario(cold: bool):
        room = FakeRoom()
        adapter = channels.ChannelsClient(room)
        adapter.cold_start = cold

        async def foreground():
            return False
        adapter.ensure_android_foreground = foreground

        count = {"stops": 0, "plays": 0, "reads": 0}
        async def api(method, endpoint):
            if endpoint == "stop":
                count["stops"] += 1
                return {}
            if endpoint.startswith("play/channel/"):
                count["plays"] += 1
                return {}
            if endpoint == "status":
                count["reads"] += 1
                # The app's API is up but it ignores both early play
                # requests while building the guide. The third works.
                if count["plays"] >= 3:
                    return {"status": "playing", "channel": {"number": "2.1"}}
                return {"status": "stopped", "channel": {}}
            raise AssertionError(endpoint)
        adapter._api = api
        if cold:
            assert await adapter.android_tune("2.1") == "verified_channel"
            assert count["plays"] == 3
            assert count["stops"] == 2
            assert count["reads"] >= 3
            assert "cold-start attempt" in room.tune_detail
            assert room.notified > 0
        else:
            with pytest.raises(RuntimeError, match="warm-tune attempts"):
                await adapter.android_tune("2.1")
            assert count["plays"] == 2
            assert count["stops"] == 1
            assert room.notified == 0

    asyncio.run(scenario(True))
    asyncio.run(scenario(False))


def test_cold_api_preflight_waits_beyond_warm_limit(monkeypatch):
    channels = _module()
    async def skip_wait(_delay):
        return
    monkeypatch.setattr(channels.asyncio, "sleep", skip_wait)

    async def scenario(cold):
        adapter = channels.ChannelsClient(FakeRoom())
        adapter.cold_start = cold
        async def foreground():
            return False
        adapter.ensure_android_foreground = foreground
        count = {"probes": 0}
        async def api(method, endpoint):
            if endpoint == "status":
                count["probes"] += 1
                if count["probes"] <= 7:
                    raise RuntimeError("Channels app still starting")
                return {"status": "playing", "channel": {"number": "2.1"}}
            return {}
        adapter._api = api
        if cold:
            assert await adapter.android_tune("2.1") == "verified_channel"
            assert count["probes"] >= 9  # readiness + confirm
        else:
            with pytest.raises(RuntimeError, match="readiness timed out"):
                await adapter.android_tune("2.1")
            assert count["probes"] == 5

    asyncio.run(scenario(True))
    asyncio.run(scenario(False))


def test_foreground_launch_alone_is_a_cold_start(monkeypatch):
    channels = _module()
    async def skip_wait(_delay):
        return
    monkeypatch.setattr(channels.asyncio, "sleep", skip_wait)
    adapter = channels.ChannelsClient(FakeRoom())
    adapter.cold_start = False
    async def foreground():
        return True
    adapter.ensure_android_foreground = foreground
    count = {"plays": 0}
    async def api(method, endpoint):
        if endpoint.startswith("play/channel/"):
            count["plays"] += 1
            return {}
        if endpoint == "status":
            if count["plays"] >= 3:
                return {"status": "playing", "channel": {"number": "2.1"}}
            return {"status": "stopped"}
        return {}
    adapter._api = api
    assert asyncio.run(adapter.android_tune("2.1")) == "verified_channel"
    assert count["plays"] == 3


def test_tivo_channels_beta_can_launch_without_adb_and_verifies_foreground(monkeypatch):
    channels = _module()
    async def skip_wait(_delay):
        return
    monkeypatch.setattr(channels.asyncio, "sleep", skip_wait)

    class States:
        activity = "com.android.tv.launcher"
        def get(self, entity):
            if entity == "remote.mbr4k_tivo":
                return types.SimpleNamespace(attributes={"current_activity": self.activity})
            return types.SimpleNamespace(attributes={})

    async def scenario():
        states = States()
        room = FakeRoom()
        room.streamer_type = "android_tv"
        room.config = {
            "streamer_media": "media_player.mbr4k_tivo",
            "streamer_remote": "remote.mbr4k_tivo",
            "channels_app": "com.getchannels.dvr.app.beta",
        }
        room.hass = types.SimpleNamespace(states=states)
        calls = []
        async def launch(name):
            calls.append(name)
            states.activity = "com.getchannels.dvr.app.beta"
        room.async_launch_app = launch
        adapter = channels.ChannelsClient(room)
        assert await adapter.ensure_android_foreground() is True
        assert calls == ["Channels"]

    asyncio.run(scenario())


def test_android_foreground_fails_closed_without_launch_method(monkeypatch):
    channels = _module()
    async def skip_wait(_delay):
        return
    monkeypatch.setattr(channels.asyncio, "sleep", skip_wait)

    async def scenario(package, streamer_type):
        room = FakeRoom()
        room.streamer_type = streamer_type
        room.config = {
            "streamer_media": "media_player.box",
            "streamer_remote": "remote.box",
            "channels_app": package,
        }
        room.hass = types.SimpleNamespace(states=types.SimpleNamespace(
            get=lambda entity: types.SimpleNamespace(attributes={
                "current_activity": "com.android.tv.launcher"
            })
        ))
        async def must_not_launch(_):
            raise AssertionError("no launch permitted")
        room.async_launch_app = must_not_launch
        with pytest.raises(RuntimeError, match="not the foreground"):
            await channels.ChannelsClient(room).ensure_android_foreground()

    asyncio.run(scenario("", "android_tv"))
    asyncio.run(scenario("com.getchannels.dvr.app.beta", "integrated_android_tv"))


def test_tivo_launch_does_not_tune_if_activity_stays_launcher(monkeypatch):
    channels = _module()
    async def skip_wait(_delay):
        return
    monkeypatch.setattr(channels.asyncio, "sleep", skip_wait)

    async def scenario():
        room = FakeRoom()
        room.streamer_type = "android_tv"
        room.config = {
            "streamer_media": "media_player.box",
            "streamer_remote": "remote.box",
            "channels_app": "com.getchannels.dvr.app.beta",
        }
        room.hass = types.SimpleNamespace(states=types.SimpleNamespace(
            get=lambda entity: types.SimpleNamespace(attributes={
                "current_activity": "com.android.tv.launcher",
            })
        ))
        async def no_effect(_):
            return
        room.async_launch_app = no_effect
        with pytest.raises(RuntimeError, match="could not be verified"):
            await channels.ChannelsClient(room).ensure_android_foreground()

    asyncio.run(scenario())


def test_tivo_activity_appears_after_old_four_second_window(monkeypatch):
    """A cold TiVo launcher taking >4s must now pass bounded verification."""
    channels = _module()
    original_sleep = asyncio.sleep
    ticks = {"elapsed": 0.0, "launches": 0}

    async def advance(seconds):
        ticks["elapsed"] += seconds
        await original_sleep(0)

    monkeypatch.setattr(channels.asyncio, "sleep", advance)

    class States:
        def get(self, entity):
            if entity == "remote.kitchen4k_tivo":
                app = (
                    "com.getchannels.dvr.app.beta"
                    if ticks["elapsed"] >= 8
                    else "com.google.android.tvlauncher"
                )
                return types.SimpleNamespace(attributes={"current_activity": app})
            return types.SimpleNamespace(attributes={})

    async def scenario():
        room = FakeRoom()
        room.streamer_type = "android_tv"
        room.config = {
            "streamer_media": "media_player.kitchen4k_tivo",
            "streamer_remote": "remote.kitchen4k_tivo",
            "channels_app": "com.getchannels.dvr.app.beta",
        }
        room.hass = types.SimpleNamespace(states=States())
        async def launch(name):
            assert name == "Channels"
            ticks["launches"] += 1
        room.async_launch_app = launch
        adapter = channels.ChannelsClient(room)
        assert await adapter.ensure_android_foreground() is True
        assert ticks["elapsed"] >= 8
        assert ticks["launches"] == 1
        assert room.tune_detail.startswith("Waiting for Channels to become foreground")

    asyncio.run(scenario())


def test_tivo_launcher_persists_entire_window_and_fails_safely(monkeypatch):
    channels = _module()
    original_sleep = asyncio.sleep
    ticks = {"elapsed": 0}

    async def advance(seconds):
        ticks["elapsed"] += seconds
        await original_sleep(0)

    monkeypatch.setattr(channels.asyncio, "sleep", advance)

    class States:
        def get(self, entity):
            if entity == "remote.kitchen4k_tivo":
                return types.SimpleNamespace(attributes={
                    "current_activity": "com.google.android.tvlauncher",
                })
            # Even if media reports Channels, the remote's explicit
            # foreground launcher identity wins. Never blind tune.
            return types.SimpleNamespace(attributes={
                "app_id": "com.getchannels.dvr.app.beta",
            })

    async def scenario():
        room = FakeRoom()
        room.streamer_type = "android_tv"
        room.config = {
            "streamer_media": "media_player.kitchen4k_tivo",
            "streamer_remote": "remote.kitchen4k_tivo",
            "channels_app": "com.getchannels.dvr.app.beta",
        }
        room.hass = types.SimpleNamespace(states=States())
        calls = []
        async def launch(name):
            calls.append(name)
        room.async_launch_app = launch
        adapter = channels.ChannelsClient(room)
        with pytest.raises(RuntimeError, match="after ~13 seconds") as exc:
            await adapter.ensure_android_foreground()
        assert "com.google.android.tvlauncher" in str(exc.value)
        assert "media_player.kitchen4k_tivo" in str(exc.value)
        assert ticks["elapsed"] >= 12.5
        assert calls == ["Channels"]

    asyncio.run(scenario())


def test_apple_live_channel_change_skips_stop_and_rewake(monkeypatch):
    """Warm Channels deep links must not stop the stream or retrigger HDMI/CEC."""
    channels = _module()
    async def no_wait(_seconds):
        return
    monkeypatch.setattr(channels.asyncio, "sleep", no_wait)

    class States:
        def get(self, entity):
            return types.SimpleNamespace(
                state="playing",
                attributes={"app_id": "com.getchannels.dvr.app", "source_list": ["Channels", "Netflix"]},
            )

    async def run():
        room = FakeRoom()
        room.streamer_type = "apple_tv"
        room.config = {
            "streamer_media": "media_player.basement_atv_2",
            "streamer_remote": "remote.basement_atv_2",
            "channels_scheme": "channels",
            "apple_post_tune_guard_seconds": 0,
        }
        room.hass = types.SimpleNamespace(states=States())
        calls = []
        async def call_optional(domain, action, entity, **kwargs):
            calls.append((domain, action, entity, kwargs))
        async def call_required(domain, action, entity, **kwargs):
            calls.append((domain, action, entity, kwargs))
        room.call_optional = call_optional
        room.call_required = call_required
        result = await channels.ChannelsClient(room).apple_tune("5.1")
        assert result == "playback_confirmed_channel_unverified"
        assert calls == [(
            "media_player", "play_media", "media_player.basement_atv_2",
            {"media_content_type": "url", "media_content_id": "channels://play/channel/5.1"},
        )]

    asyncio.run(run())


def test_apple_cold_tune_preserves_bounded_stop_and_deeplink(monkeypatch):
    channels = _module()
    async def no_wait(_seconds):
        return
    monkeypatch.setattr(channels.asyncio, "sleep", no_wait)

    class States:
        def __init__(self):
            self.state = "playing"
            self.app_id = "com.netflix"

        def get(self, entity):
            return types.SimpleNamespace(
                state=self.state,
                attributes={"app_id": self.app_id, "source_list": ["Channels", "Netflix"]},
            )

    async def run():
        room = FakeRoom()
        room.streamer_type = "apple_tv"
        room.config = {
            "streamer_media": "media_player.basement_atv_2",
            "streamer_remote": "remote.basement_atv_2",
            "channels_scheme": "channels",
            "apple_post_tune_guard_seconds": 0,
        }
        states = States()
        room.hass = types.SimpleNamespace(states=states)
        calls = []
        async def service(domain, action, entity, **kwargs):
            calls.append(action)
            if action == "media_stop":
                states.state = "idle"
            elif action == "play_media":
                states.state = "playing"
                states.app_id = "com.getchannels.dvr.app"
        room.call_optional = service
        room.call_required = service
        assert await channels.ChannelsClient(room).apple_tune("5.1") == (
            "playback_confirmed_channel_unverified"
        )
        assert "media_stop" in calls
        assert "select_source" in calls
        assert "play_media" in calls

    asyncio.run(run())



def test_channels_home_uses_library_api_not_android_home(monkeypatch):
    """TiVo logo/remapped Home opens Channels Library, not Android launcher."""
    channels = _module()
    room = FakeRoom()
    room.streamer_type = "android_tv"
    room.config = {
        "streamer_media": "media_player.kitchen4k_tivo_2",
        "streamer_remote": "remote.kitchen4k_tivo",
        "channels_ip": "192.168.1.145",
        "channels_app": "com.getchannels.dvr.app.beta",
    }
    calls = []
    adapter = channels.ChannelsClient(room)

    async def foreground():
        calls.append(("foreground",))
        return False

    async def api(method, endpoint):
        calls.append((method, endpoint))
        return {}

    adapter.ensure_android_foreground = foreground
    adapter._api = api
    asyncio.run(adapter.channels_home())
    assert calls == [
        ("foreground",),
        ("POST", "navigate/Library"),
    ]


def test_channels_home_apple_deep_links_to_library_only():
    channels = _module()
    room = FakeRoom()
    room.streamer_type = "apple_tv"
    room.config = {
        "streamer_media": "media_player.basement_atv_2",
        "streamer_remote": "remote.basement_atv_2",
        "channels_scheme": "channels",
    }
    calls = []
    async def required(domain, action, entity, **kwargs):
        calls.append((domain, action, entity, kwargs))
    room.call_required = required
    adapter = channels.ChannelsClient(room)
    asyncio.run(adapter.channels_home())
    assert calls == [(
        "media_player", "play_media", "media_player.basement_atv_2",
        {
            "media_content_type": "url",
            "media_content_id": "channels://navigate/Library",
        },
    )]



def test_custom_android_package_can_be_launched_and_verified(monkeypatch):
    """A manually entered app package must work, not just appear in UI."""
    channels = _module()
    async def skip_wait(_delay):
        return
    monkeypatch.setattr(channels.asyncio, "sleep", skip_wait)

    class States:
        activity = "com.google.android.tvlauncher"

        def get(self, entity):
            if entity == "remote.custom_box":
                return types.SimpleNamespace(
                    attributes={"current_activity": self.activity}
                )
            return types.SimpleNamespace(attributes={})

    async def scenario():
        states = States()
        room = FakeRoom()
        room.streamer_type = "android_tv"
        room.config = {
            "streamer_media": "media_player.custom_box",
            "streamer_remote": "remote.custom_box",
            "channels_app": "com.getchannels.dvr.custom",
        }
        room.hass = types.SimpleNamespace(states=states)
        calls = []
        async def launch(name):
            calls.append(name)
            states.activity = "com.getchannels.dvr.custom"
        room.async_launch_app = launch
        adapter = channels.ChannelsClient(room)
        assert await adapter.ensure_android_foreground() is True
        assert calls == ["Channels"]

    asyncio.run(scenario())
