"""Exercise HA shortcut/hold routing without installing the HA runtime."""

import asyncio
import importlib
import json
from pathlib import Path
import sys
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch


def load_physical():
    package = "charm_offline_physical"
    pkg = ModuleType(package)
    pkg.__path__ = [str(Path(__file__).resolve().parents[1] / "custom_components/charm")]
    decor = lambda fn: fn
    websocket = SimpleNamespace(websocket_command=lambda _: decor, async_response=decor)
    stubs = {
        package: pkg,
        package + ".channels": SimpleNamespace(ChannelsClient=object),
        "voluptuous": SimpleNamespace(Required=lambda k, **kw: k, Optional=lambda k, **kw: k,
                                     In=Mock(), All=Mock(), Length=Mock(), Any=Mock()),
        "homeassistant": ModuleType("homeassistant"),
        "homeassistant.components": SimpleNamespace(websocket_api=websocket),
        "homeassistant.const": SimpleNamespace(EVENT_HOMEASSISTANT_STOP="stop"),
        "homeassistant.core": SimpleNamespace(callback=decor),
        "homeassistant.exceptions": SimpleNamespace(HomeAssistantError=RuntimeError),
        "homeassistant.helpers": ModuleType("homeassistant.helpers"),
        "homeassistant.helpers.storage": SimpleNamespace(Store=Mock),
    }
    with patch.dict(sys.modules, stubs):
        return importlib.import_module(package + ".physical")


class TestOfflineShortcuts(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.p = load_physical()
        self.uid = "bridge/112233445566"
        states = {entity: SimpleNamespace(entity_id=entity, state="on", name=entity)
                  for entity in ("light.family", "script.movie", "scene.movie")}
        self.hass = SimpleNamespace(loop=asyncio.get_running_loop(),
            states=SimpleNamespace(get=states.get, async_all=lambda d: [
                state for entity, state in states.items() if entity.startswith(d + ".")]),
            async_create_task=lambda coro, name: asyncio.create_task(coro, name=name))
        self.room = SimpleNamespace(entry_id="room", name="Family", hass=self.hass,
                                    call_required=AsyncMock(), favorites=[], streamer_type="apple_tv")
        self.hass.data = {"charm": {"rooms": {"room": self.room}}}
        self.router = self.p.Remotes(self.hass)
        self.router.store.async_save = AsyncMock()
        self.router.subscribe = AsyncMock()
        self.binding = dict(uid=self.uid, room="room", name="TiVo", op="save", numbers=True,
                            overrides={"thumbs_up": "light_on:light.family",
                                       "red": "script:script.movie", "blue": "scene:scene.movie"},
                            holds={"thumbs_up": "light_brighter:light.family",
                                   "thumbs_down": "light_dimmer:light.family"})
        await self.router.edit(self.binding)

    def event(self, button, action="press"):
        self.router.receive(SimpleNamespace(retain=False,
            topic="charm/bridge/bridge/remote/112233445566/event",
            payload=json.dumps(dict(bridge_id="bridge", remote_id="112233445566",
                                    button=button, action=action))))

    async def test_script_scene_and_tap(self):
        for k in ("red", "blue"):
            self.event(k)
            self.event(k, "repeat")
            self.event(k, "release")
        self.event("thumbs_up")
        self.event("thumbs_up", "release")
        await asyncio.sleep(0)
        self.assertEqual(self.room.call_required.await_count, 3)
        for args in [("script", "turn_on", "script.movie"), ("scene", "turn_on", "scene.movie"),
                     ("light", "turn_on", "light.family")]:
            self.room.call_required.assert_any_await(*args)

    async def test_pip_mapping_only_controls_active_channels(self):
        self.room.active_channels_ip = Mock(return_value="192.168.1.5")
        self.room.async_send_key = AsyncMock()
        await self.router.edit(dict(self.binding, overrides={"red": "pip_toggle"}))
        self.event("red")
        self.event("red", "repeat")
        self.event("red", "release")
        await asyncio.sleep(0)
        self.room.async_send_key.assert_awaited_once_with("pip_toggle")
        self.room.active_channels_ip.return_value = ""
        self.event("red")
        await asyncio.sleep(0)
        self.assertEqual(self.room.async_send_key.await_count, 1)

    async def test_hold_stops_and_no_tap(self):
        with patch.object(self.p, "CUSTOM_HOLD_SECONDS", 0.025), patch.object(
                self.p, "LIGHT_STEP_INTERVAL", 0.02):
            self.event("thumbs_up")
            await asyncio.sleep(0.1)
            self.event("thumbs_up", "release")
            count = self.room.call_required.await_count
            self.assertGreaterEqual(count, 2)
            await asyncio.sleep(0.06)
            self.assertEqual(count, self.room.call_required.await_count)
            for call in self.room.call_required.await_args_list:
                self.assertEqual(call.kwargs, {"brightness_step_pct": 5})

    async def test_missing_release_bounded(self):
        with patch.object(self.p, "CUSTOM_HOLD_SECONDS", 0.02), patch.object(
                self.p, "CUSTOM_HOLD_LIMIT", 0.07), patch.object(
                self.p, "LIGHT_STEP_INTERVAL", 0.02):
            self.event("thumbs_down")
            await asyncio.sleep(0.14)
            count = self.room.call_required.await_count
            self.assertGreaterEqual(count, 1)
            await asyncio.sleep(0.06)
            self.assertEqual(count, self.room.call_required.await_count)
            self.event("thumbs_down", "release")

    async def test_double_tap_and_hold(self):
        await self.router.edit(dict(self.binding, doubles={"thumbs_up": "script:script.movie"}))
        with patch.object(self.p, "DOUBLE_TAP_SECONDS", 0.04), patch.object(
                self.p, "CUSTOM_HOLD_SECONDS", 0.02), patch.object(
                self.p, "LIGHT_STEP_INTERVAL", 0.02):
            self.event("thumbs_up")
            self.event("thumbs_up", "release")
            await asyncio.sleep(0)
            self.room.call_required.assert_not_awaited()
            self.event("thumbs_up")
            self.event("thumbs_up", "release")
            await asyncio.sleep(0.06)
            self.room.call_required.assert_awaited_once_with("script", "turn_on", "script.movie")
            self.room.call_required.reset_mock()
            self.event("thumbs_up")
            self.event("thumbs_up", "release")
            await asyncio.sleep(0.06)
            self.room.call_required.assert_awaited_once_with("light", "turn_on", "light.family")
            self.room.call_required.reset_mock()
            self.event("thumbs_up")
            await asyncio.sleep(0.06)
            self.event("thumbs_up", "release")
            await asyncio.sleep(0.06)
            self.assertGreaterEqual(self.room.call_required.await_count, 1)
            for call in self.room.call_required.await_args_list:
                self.assertEqual(call.kwargs, {"brightness_step_pct": 5})

    async def test_info_and_opt_in_record(self):
        self.room.active_channels_ip = Mock(return_value="192.168.1.5")
        self.room.async_send_key = AsyncMock()
        self.room.async_program_info = AsyncMock()
        self.event("properties")
        self.event("record")
        await asyncio.sleep(0)
        self.room.async_program_info.assert_awaited_once()
        self.room.async_send_key.assert_not_awaited()
        await self.router.edit(dict(self.binding, overrides={"record": "record_hold"}))
        with patch.object(self.p, "CUSTOM_HOLD_SECONDS", 0.02):
            self.event("record")
            self.event("record", "release")
            await asyncio.sleep(0.03)
            self.room.async_send_key.assert_not_awaited()
            self.event("record")
            await asyncio.sleep(0.04)
            self.room.async_send_key.assert_not_awaited()
            self.event("record", "repeat")
            self.event("record", "release")
            await asyncio.sleep(0)
            self.room.async_send_key.assert_awaited_once_with("record_toggle")
            self.event("record", "release")
            await asyncio.sleep(0)
            self.assertEqual(self.room.async_send_key.await_count, 1)
        self.room.active_channels_ip.return_value = ""
        self.room.async_program_info.reset_mock()
        self.event("properties")
        await asyncio.sleep(0)
        self.room.async_program_info.assert_not_awaited()

    async def test_validation_and_unload(self):
        for action in ("script:light.family", "scene:scene.nonexistent", "shell:script.movie"):
            with self.assertRaises(ValueError):
                await self.router.edit(dict(self.binding, overrides={"red": action}))
        with self.assertRaises(ValueError):
            await self.router.edit(dict(self.binding, holds={"power": "scene:scene.movie"}))
        with patch.object(self.p, "CUSTOM_HOLD_SECONDS", 0.02):
            self.event("thumbs_up")
            self.router.unload(self.room)
            await asyncio.sleep(0.05)
            self.room.call_required.assert_not_awaited()

    async def asyncTearDown(self):
        self.router.stop(None)
        await asyncio.sleep(0)
