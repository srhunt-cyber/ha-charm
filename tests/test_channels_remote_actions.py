"""Offline regression tests for expanded Channels button mappings."""
import ast
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

from test_physical_ha_actions import load_physical

ROOT = Path(__file__).resolve().parents[1] / "custom_components/charm"


class ChannelActionsTest(unittest.IsolatedAsyncioTestCase):
    async def test_route_defaults_and_legacy_marker_actions(self):
        p = load_physical()
        room = SimpleNamespace(active_channels_ip=Mock(return_value="192.168.1.5"),
                               async_send_key=AsyncMock(), async_launch_app=AsyncMock(),
                               async_channels_section=AsyncMock())
        expected = {"previous": "seek_backward", "next": "seek_forward",
                    "scan_000c00ce": "chapter_forward"}
        for button, action in expected.items():
            await p.route(room, p.S6V_BUTTONS[button][1])
            room.async_send_key.assert_awaited_with(action)
        await p.route(room, "next")
        room.async_send_key.assert_awaited_with("chapter_forward")
        await p.route(room, "previous")
        room.async_send_key.assert_awaited_with("chapter_backward")
        await p.route(room, p.S6V_BUTTONS["scan_000c01c8"][1])
        room.async_launch_app.assert_awaited_once_with("Netflix")
        await p.route(room, "channels_recordings")
        room.async_channels_section.assert_awaited_once_with("Recordings")

    async def test_api_actions_require_foreground(self):
        p = load_physical()
        room = SimpleNamespace(active_channels_ip=Mock(return_value="192.168.1.5"),
                               async_send_key=AsyncMock())
        keys = ("seek_forward_900", "seek_backward_900", "channels_cc",
                "channels_stats", "channels_mute", "channels_stop",
                "channels_resume", "channels_channel_down")
        for key in keys:
            self.assertIn(key, p.ACTIONS)
            await p.route(room, key)
            room.async_send_key.assert_awaited_with(key)
        room.async_send_key.reset_mock()
        room.active_channels_ip.return_value = ""
        for key in keys:
            await p.route(room, key)
        room.async_send_key.assert_not_awaited()

    async def test_exact_relative_api_endpoint(self):
        p = load_physical()
        tree = ast.parse((ROOT / "room.py").read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CharmRoom")
        func = next(n for n in cls.body if getattr(n, "name", None) == "async_channels_transport")
        scope = dict(__package__="charm_test_endpoint", HomeAssistantError=RuntimeError,
                     CHANNELS_COMMANDS=p.CHANNELS_COMMANDS)
        exec(compile(ast.Module(body=[func], type_ignores=[]), "room.py", "exec"), scope)
        room = SimpleNamespace(active_channels_ip=Mock(return_value="192.168.1.5"), hass=object())
        response = AsyncMock()
        response.raise_for_status = Mock()
        cm = AsyncMock()
        cm.__aenter__.return_value = response
        session = SimpleNamespace(post=Mock(return_value=cm))
        with patch.dict(sys.modules, {
            "charm_test_endpoint.favorites": SimpleNamespace(channels_url=lambda ip: f"http://{ip}:57000/api"),
            "homeassistant.helpers.aiohttp_client": SimpleNamespace(async_get_clientsession=lambda h: session),
            "aiohttp": SimpleNamespace(ClientTimeout=lambda **kw: kw),
        }):
            for key, endpoint in p.CHANNELS_COMMANDS.items():
                if key == "record_toggle":
                    continue
                await scope["async_channels_transport"](room, key)
                self.assertEqual(session.post.call_args.args[0], f"http://192.168.1.5:57000/api/{endpoint}")
                self.assertFalse(session.post.call_args.kwargs["allow_redirects"])
            self.assertEqual(p.CHANNELS_COMMANDS["seek_forward_900"], "seek/900")
            self.assertEqual(p.CHANNELS_COMMANDS["seek_backward_900"], "seek/-900")
            room.active_channels_ip.return_value = ""
            session.post.reset_mock()
            with self.assertRaises(RuntimeError):
                await scope["async_channels_transport"](room, "seek_forward_900")
            session.post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
