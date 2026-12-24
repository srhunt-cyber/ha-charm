"""Offline regression coverage for the opt-in Apple TV and Android TV Guide PiP path."""
import ast
import asyncio
import logging
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch


class GuidePiPTest(unittest.IsolatedAsyncioTestCase):
    async def run_guide(self, *, config=None, platform="apple_tv",
                        ip="192.168.1.138", status=None, fail=None,
                        power=True, change_ip=False):
        calls = []
        status = {"status": "playing", "channel": {"number": "109.1"}} if status is None else status

        def context(method, url, **kwargs):
            calls.append((method, url))
            self.assertFalse(kwargs["allow_redirects"])
            response = SimpleNamespace(raise_for_status=Mock(), json=AsyncMock(return_value=status))
            if fail == method:
                response.raise_for_status.side_effect = RuntimeError("unavailable")
            cm = AsyncMock()
            cm.__aenter__.return_value = response
            return cm

        async def guide():
            calls.append(("guide", None))

        async def wake():
            calls.append(("power", None))

        room = SimpleNamespace(
            config=config or {}, streamer_type=platform, is_on=power,
            active_channels_ip=Mock(side_effect=[ip, ""] if change_ip else None, return_value=ip),
            _interrupt_apple_tune=AsyncMock(), async_power_on=wake,
            hass=object(), room_id="test", name="Media Room",
        )
        path = Path(__file__).resolve().parents[1] / "custom_components/charm/room.py"
        tree = ast.parse(path.read_text())
        cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "CharmRoom")
        code = ast.Module(body=[n for n in cls.body if isinstance(n, ast.AsyncFunctionDef)
                                and n.name in ("async_guide", "_async_guide_pip")], type_ignores=[])
        scope = dict(
            __package__="charm_guide_pip_test", STREAMER_APPLE="apple_tv",
            STREAMER_ANDROID="android_tv", STREAMER_INTEGRATED="integrated_android_tv",
            CONF_GUIDE_PIP="guide_pip", _LOGGER=logging.getLogger(__name__),
            asyncio=SimpleNamespace(sleep=AsyncMock()),
            HomeAssistantError=RuntimeError, ChannelsClient=lambda r: SimpleNamespace(guide=guide),
        )
        exec(compile(code, str(path), "exec"), scope)
        room._async_guide_pip = lambda: scope["_async_guide_pip"](room)
        session = SimpleNamespace(get=lambda url, **kw: context("GET", url, **kw),
                                  post=lambda url, **kw: context("POST", url, **kw))
        with patch.dict(sys.modules, {
            "charm_guide_pip_test.favorites": SimpleNamespace(channels_url=lambda ip: f"http://{ip}:57000/api"),
            "homeassistant.helpers.aiohttp_client": SimpleNamespace(async_get_clientsession=lambda h: session),
            "aiohttp": SimpleNamespace(ClientTimeout=lambda **kw: kw),
        }):
            await scope["async_guide"](room)
        return calls

    async def test_existing_default_unchanged(self):
        self.assertEqual(await self.run_guide(), [("guide", None)])
        self.assertEqual(await self.run_guide(config={"guide_pip": False}), [("guide", None)])

    async def test_live_toggles_once_before_guide(self):
        self.assertEqual(await self.run_guide(config={"guide_pip": True}), [
            ("GET", "http://192.168.1.138:57000/api/status"),
            ("POST", "http://192.168.1.138:57000/api/toggle_pip"),
            ("guide", None),
        ])

    async def test_android_live_toggles_once_before_guide(self):
        for platform in ("android_tv", "integrated_android_tv"):
            with self.subTest(platform=platform):
                self.assertEqual(await self.run_guide(config={"guide_pip": True}, platform=platform), [
                    ("power", None),
                    ("GET", "http://192.168.1.138:57000/api/status"),
                    ("POST", "http://192.168.1.138:57000/api/toggle_pip"),
                    ("guide", None),
                ])
                for config in ({}, {"guide_pip": False}):
                    self.assertEqual(await self.run_guide(config=config, platform=platform),
                                     [("power", None), ("guide", None)])

    async def test_non_live_missing_client_and_foreground(self):
        opts = {"guide_pip": True}
        for status in (
            [], {}, {"status": "idle"},
            {"status": "playing", "recording": {"id": 1}, "channel": {"number": "1"}},
            {"status": "playing", "multiview": True, "channel": {"number": "1"}},
        ):
            calls = await self.run_guide(config=opts, status=status)
            self.assertEqual([method for method, _ in calls], ["GET", "guide"])
        self.assertEqual(await self.run_guide(config=opts, ip=""), [("guide", None)])
        for platform in ("android_tv", "integrated_android_tv"):
            self.assertEqual(await self.run_guide(config=opts, platform=platform, ip=""),
                             [("power", None), ("guide", None)])
            calls = await self.run_guide(config=opts, platform=platform, status={"status": "stopped"})
            self.assertEqual([method for method, _ in calls], ["power", "GET", "guide"])
            calls = await self.run_guide(config=opts, platform=platform, change_ip=True)
            self.assertEqual([method for method, _ in calls], ["power", "GET", "guide"])
        self.assertEqual(await self.run_guide(config=opts, platform="unsupported"),
                         [("power", None), ("guide", None)])
        calls = await self.run_guide(config=opts, change_ip=True)
        self.assertEqual([method for method, _ in calls], ["GET", "guide"])

    async def test_api_failure_does_not_break_guide_or_retry_toggle(self):
        for failing, expected in (("GET", ["GET", "guide"]), ("POST", ["GET", "POST", "guide"])):
            calls = await self.run_guide(config={"guide_pip": True}, fail=failing)
            self.assertEqual([method for method, _ in calls], expected)
            for platform in ("android_tv", "integrated_android_tv"):
                calls = await self.run_guide(config={"guide_pip": True}, platform=platform, fail=failing)
                self.assertEqual([method for method, _ in calls], ["power", *expected])
