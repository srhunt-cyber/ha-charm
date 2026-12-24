"""Offline regression coverage for native physical Live TV and Enter/Last."""
import ast
import logging
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "charm"
LIVE = {"status": "playing", "channel": {"number": "5.1"}}


def methods(file, cls_name, names, scope):
    path = ROOT / file
    tree = ast.parse(path.read_text())
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == cls_name)
    code = ast.Module(body=[n for n in cls.body if getattr(n, "name", None) in names], type_ignores=[])
    exec(compile(code, str(path), "exec"), scope)
    return scope


class LiveButtonsTest(unittest.IsolatedAsyncioTestCase):
    async def run_button(self, name, *, status=LIVE, ip="192.168.1.106", fail=None, changed=False):
        calls = []
        def context(method, url, **kwargs):
            self.assertFalse(kwargs["allow_redirects"])
            calls.append((method, url.rsplit("/api/", 1)[-1]))
            response = SimpleNamespace(raise_for_status=Mock(), json=AsyncMock(return_value=status))
            if fail == method:
                response.raise_for_status.side_effect = RuntimeError("unavailable")
            cm = AsyncMock()
            cm.__aenter__.return_value = response
            return cm

        room = SimpleNamespace(
            active_channels_ip=Mock(return_value=ip, side_effect=[ip, ""] if changed else None),
            hass=object(), room_id="test", name="Room",
            _interrupt_apple_tune=AsyncMock(),
            async_watch=AsyncMock(side_effect=lambda: calls.append(("watch", None))),
        )
        scope = methods("room.py", "CharmRoom",
                        {"async_live_tv_button", "async_previous_channel", "_async_live_button_command"},
                        {"__package__": "charm_live_buttons_test",
                         "_LOGGER": logging.getLogger(__name__), "HomeAssistantError": RuntimeError})
        room._async_live_button_command = lambda endpoint: scope["_async_live_button_command"](room, endpoint)
        session = SimpleNamespace(get=lambda u, **kw: context("GET", u, **kw),
                                  post=lambda u, **kw: context("POST", u, **kw))
        with patch.dict(sys.modules, {
            "charm_live_buttons_test.favorites": SimpleNamespace(channels_url=lambda ip: f"http://{ip}:57000/api"),
            "homeassistant.helpers.aiohttp_client": SimpleNamespace(async_get_clientsession=lambda h: session),
            "aiohttp": SimpleNamespace(ClientTimeout=lambda **kw: kw),
        }):
            if fail == "POST":
                with self.assertRaisesRegex(RuntimeError, "live button command failed"):
                    await scope[name](room)
            else:
                await scope[name](room)
        return calls

    async def test_live_button_native(self):
        self.assertEqual(await self.run_button("async_live_tv_button"),
                         [("GET", "status"), ("POST", "navigate/Live%20TV")])

    async def test_enter_last_native(self):
        self.assertEqual(await self.run_button("async_previous_channel"),
                         [("GET", "status"), ("POST", "previous_channel")])

    async def test_paused_live_is_eligible(self):
        self.assertEqual(await self.run_button("async_live_tv_button", status={**LIVE, "status": "paused"}),
                         [("GET", "status"), ("POST", "navigate/Live%20TV")])

    async def test_no_native_command_without_confirmed_live(self):
        for status in ({}, [], {"status": "idle"}, {**LIVE, "recording": {"id": 1}},
                       {**LIVE, "multiview": True}, {"status": "playing"}):
            self.assertEqual(await self.run_button("async_live_tv_button", status=status),
                             [("GET", "status"), ("watch", None)])
            self.assertEqual(await self.run_button("async_previous_channel", status=status),
                             [("GET", "status")])
        self.assertEqual(await self.run_button("async_live_tv_button", ip=""), [("watch", None)])
        self.assertEqual(await self.run_button("async_previous_channel", ip=""), [])

    async def test_fallback_only_before_post(self):
        for kwargs in ({"changed": True}, {"fail": "GET"}):
            self.assertEqual(await self.run_button("async_live_tv_button", **kwargs),
                             [("GET", "status"), ("watch", None)])
            self.assertEqual(await self.run_button("async_previous_channel", **kwargs), [("GET", "status")])
        self.assertEqual(await self.run_button("async_live_tv_button", fail="POST"),
                         [("GET", "status"), ("POST", "navigate/Live%20TV")])
        self.assertEqual(await self.run_button("async_previous_channel", fail="POST"),
                         [("GET", "status"), ("POST", "previous_channel")])

    async def test_physical_dispatch(self):
        path = ROOT / "physical.py"
        tree = ast.parse(path.read_text())
        statements = [n for n in tree.body if isinstance(n, ast.AsyncFunctionDef) and n.name == "route"]
        scope = dict(ha_action=lambda _: None, POWER=set(), NAV=set(), TRANSPORT={}, AUDIO=set())
        exec(compile(ast.Module(body=statements, type_ignores=[]), str(path), "exec"), scope)
        room = SimpleNamespace(async_live_tv_button=AsyncMock(), async_previous_channel=AsyncMock())
        await scope["route"](room, "watch")
        await scope["route"](room, "enter_digits")
        room.async_live_tv_button.assert_awaited_once()
        room.async_previous_channel.assert_awaited_once()

    def test_pending_digits_take_priority_over_last(self):
        uid = "bridge/remote"
        room = SimpleNamespace()
        binding = dict(room="room", overrides={}, numbers=True)
        remote = SimpleNamespace(
            closed=False, learn=None, held={}, custom_held={}, double_pending={},
            bindings={uid: binding}, rooms=lambda: {"room": room},
            hass=SimpleNamespace(loop=SimpleNamespace(time=lambda: 1.0)),
            inputs={uid: ("51", object())}, finish=Mock(), clear=Mock(), enqueue=Mock(),
        )
        scope = methods("physical.py", "Remotes", {"receive"}, dict(
            parse_event=lambda _: (uid, "last", "press"),
            S6V_BUTTONS={"last": ("Enter / Last", "enter_digits")},
            REPEATABLE=set(), SCAN_DIRECTIONS={}, STREAMER_APPLE="apple_tv",
            ACTIONS={"enter_digits"}, ha_action=lambda _: None, callback=lambda f: f,
        ))
        scope["receive"](remote, None)
        remote.finish.assert_called_once_with(uid, room, binding)
        remote.enqueue.assert_not_called()
        remote.inputs.clear()
        scope["receive"](remote, None)
        remote.enqueue.assert_called_once_with(uid, room, binding, "enter_digits")
