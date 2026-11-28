"""Regression for multi-room startup: the CHaRM HTTP GET route is global.

The test executes the real _register_panel function extracted from
__init__.py, without installing Home Assistant in CI.
"""
from __future__ import annotations

import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "custom_components" / "charm" / "__init__.py"


def _panel_function(panel):
    tree = ast.parse(SOURCE.read_text())
    function = next(
        node for node in tree.body
        if isinstance(node, ast.AsyncFunctionDef)
        and node.name == "_register_panel"
    )
    mini = ast.Module(
        body=[ast.ImportFrom(
            module="__future__", names=[ast.alias(name="annotations")],
            level=0,
        ), function],
        type_ignores=[],
    )
    scope = {
        "asyncio": asyncio,
        "Path": Path,
        "__file__": str(SOURCE),
        "DOMAIN": "charm",
        "PANEL_VERSION": __import__("json").loads((SOURCE.parent / "manifest.json").read_text())["version"],
        "StaticPathConfig": lambda url, file, cache_headers: SimpleNamespace(
            url=url, file=file, cache_headers=cache_headers
        ),
        "panel_custom": panel,
    }
    exec(compile(ast.fix_missing_locations(mini), str(SOURCE), "exec"), scope)
    return scope["_register_panel"]


class FakeHTTP:
    def __init__(self):
        self.paths = []

    async def async_register_static_paths(self, paths):
        # Give concurrent setup calls an opportunity to collide.
        await asyncio.sleep(0)
        for path in paths:
            if path.url in self.paths:
                raise RuntimeError(
                    "Added route will never be executed, "
                    "method GET is already registered"
                )
            self.paths.append(path.url)


class FakePanel:
    def __init__(self, fail_once=False):
        self.calls = []
        self.fail_once = fail_once

    async def async_register_panel(self, hass, **kwargs):
        await asyncio.sleep(0)
        self.calls.append(kwargs["frontend_url_path"])
        if self.fail_once:
            self.fail_once = False
            raise RuntimeError("simulated panel registration failure")


def _hass():
    return SimpleNamespace(
        data={"charm": {"rooms": {}, "panel_ready": False}},
        http=FakeHTTP(),
    )


def test_10_rooms_concurrent_cannot_register_duplicate_get_route():
    panel = FakePanel()
    register = _panel_function(panel)
    hass = _hass()

    async def test():
        await asyncio.gather(*(register(hass) for _ in range(10)))

    asyncio.run(test())
    assert hass.http.paths == ["/charm_static/charm-panel.js", "/charm_static/charm-dashboard-icon.png"]
    assert panel.calls == ["charm"]
    assert hass.data["charm"]["panel_ready"] is True


def test_partial_sidebar_failure_does_not_reregister_static_route():
    panel = FakePanel(fail_once=True)
    register = _panel_function(panel)
    hass = _hass()

    async def test():
        with pytest.raises(RuntimeError, match="simulated panel"):
            await register(hass)
        assert hass.data["charm"]["panel_ready"] is False
        assert hass.data["charm"]["panel_static_ready"] is True
        await register(hass)

    asyncio.run(test())
    assert hass.http.paths == ["/charm_static/charm-panel.js", "/charm_static/charm-dashboard-icon.png"]
    assert panel.calls == ["charm", "charm"]
    assert hass.data["charm"]["panel_ready"] is True


def test_panel_registration_is_at_global_setup_not_per_room_entry():
    tree = ast.parse(SOURCE.read_text())
    funcs = {
        n.name: n for n in tree.body if isinstance(n, ast.AsyncFunctionDef)
    }

    def calls(name):
        return [
            n.func.id for n in ast.walk(funcs[name])
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
        ]

    assert "_register_panel" in calls("async_setup")
    assert "_register_panel" not in calls("async_setup_entry")
    assert "_register_panel" not in calls("async_unload_entry")
