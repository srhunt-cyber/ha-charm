"""Offline tests for the room live observation and real touch gesture."""
import ast
import asyncio
import logging
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch


def methods(**scope):
    source = Path(__file__).resolve().parents[1] / "custom_components/charm/room.py"
    tree = ast.parse(source.read_text())
    room = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "CharmRoom")
    names = {"async_refresh_last_channel", "_remember_channel", "async_program_info"}
    code = ast.Module(body=[n for n in room.body if isinstance(n, ast.AsyncFunctionDef) and n.name in names], type_ignores=[])
    scope.update(asyncio=asyncio, _LOGGER=logging.getLogger(__name__), __package__="charm_test_observe",
                 normalize_channel=str, STREAMER_APPLE="apple_tv", CONF_STREAMER_REMOTE="remote",
                 HomeAssistantError=RuntimeError)
    exec(compile(code, str(source), "exec"), scope)
    return scope


class TestLiveObservation(unittest.IsolatedAsyncioTestCase):
    async def test_external_channel_and_ambiguous_playback(self):
        f = methods()
        state = {"status": "playing", "channel": {"number": "7.1"}}
        response = SimpleNamespace(raise_for_status=Mock(), json=AsyncMock(side_effect=lambda **kw: state))
        context = AsyncMock()
        context.__aenter__.return_value = response
        session = SimpleNamespace(get=Mock(return_value=context))
        room = SimpleNamespace(_channel_tracking=True, _tune_lock=asyncio.Lock(),
            _active_tune_task=None, active_channels_ip=lambda: "192.168.1.5",
            last_channel="5.1", hass=object(), room_id="test", notify=Mock(),
            _last_channel_store=SimpleNamespace(async_save=AsyncMock()))
        room._remember_channel = lambda n: f["_remember_channel"](room, n)
        modules = {
            "charm_test_observe.favorites": SimpleNamespace(channels_url=lambda ip: "http://" + ip),
            "homeassistant.helpers.aiohttp_client": SimpleNamespace(async_get_clientsession=lambda h: session),
            "aiohttp": SimpleNamespace(ClientTimeout=lambda **kw: kw),
        }
        with patch.dict(sys.modules, modules):
            await f["async_refresh_last_channel"](room)
            self.assertEqual(room.last_channel, "7.1")
            room._last_channel_store.async_save.assert_awaited_once_with({"last_channel": "7.1"})
            await f["async_refresh_last_channel"](room)
            room.notify.assert_called_once()
            for override in ({"multiview": True}, {"recording": True}, {"status": "stopped"}):
                state = dict(status="playing", channel={"number": "9.1"}, **{k:v for k,v in override.items() if k != "status"})
                state.update(override)
                await f["async_refresh_last_channel"](room)
                self.assertEqual(room.last_channel, "7.1")

    async def test_touch_swipe(self):
        touch = SimpleNamespace(action=AsyncMock())
        entry = SimpleNamespace(domain="apple_tv", runtime_data=SimpleNamespace(atv=SimpleNamespace(touch=touch)))
        registry = SimpleNamespace(async_get=lambda h: SimpleNamespace(async_get=lambda e:
            SimpleNamespace(platform="apple_tv", config_entry_id="atv")))
        f = methods(er=registry)
        room = SimpleNamespace(streamer_type="apple_tv", active_channels_ip=lambda: "192.168.1.5",
            config={"remote": "remote.apple"}, _info_lock=asyncio.Lock(),
            hass=SimpleNamespace(config_entries=SimpleNamespace(async_get_entry=lambda e: entry)))
        with patch.dict(sys.modules, {"pyatv.const": SimpleNamespace(TouchAction=SimpleNamespace(
                Press="press", Hold="hold", Release="release"))}):
            await f["async_program_info"](room)
        calls = touch.action.await_args_list
        self.assertEqual(len(calls), 14)
        self.assertEqual(calls[0].args, (500, 400, "press"))
        self.assertEqual(calls[-1].args, (500, 1000, "release"))
        self.assertTrue(all(c.args[2] == "hold" for c in calls[1:-1]))
