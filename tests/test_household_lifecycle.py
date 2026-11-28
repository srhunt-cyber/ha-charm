"""Exercise real household config-entry setup/unload without HA runtime.

The household must never be mistaken for a TV room and must retire a
legacy room-based Alexa scene publisher before installing the global one.
"""
from __future__ import annotations

import ast
import asyncio
from pathlib import Path
from types import SimpleNamespace

import pytest

SOURCE = Path(__file__).resolve().parents[1] / "custom_components/charm/__init__.py"


def _entry_functions():
    tree = ast.parse(SOURCE.read_text())
    funcs = [
        next(
            node for node in tree.body if isinstance(node, ast.AsyncFunctionDef)
            and node.name == name
        )
        for name in ("async_setup_entry", "async_unload_entry")
    ]
    mini = ast.Module(
        body=[ast.ImportFrom(
            module="__future__", names=[ast.alias(name="annotations")],
            level=0,
        ), *funcs], type_ignores=[],
    )
    class Activity:
        def __init__(self, hass): self.started = False
        async def start(self): self.started = True
        def close(self): self.started = False
    scope = {
        "DvrActivity": Activity,
        "DOMAIN": "charm",
        "is_household_entry": lambda entry: entry.data.get("entry_type") == "household",
        "HomeAssistantError": ValueError,
    }
    exec(compile(ast.fix_missing_locations(mini), str(SOURCE), "exec"), scope)
    return scope


class Manager:
    def __init__(self, owner):
        self.entry_id = owner
        self.removed = 0
        self.refreshed = 0

    async def async_remove_all(self):
        self.removed += 1

    async def async_refresh(self):
        self.refreshed += 1


class Entries:
    def __init__(self, hass):
        self.hass = hass
        self.setup_calls = []
        self.unload_calls = []
        self.fail_forward = False

    async def async_forward_entry_setups(self, entry, platforms):
        self.setup_calls.append((entry.entry_id, tuple(platforms)))
        if self.fail_forward:
            raise RuntimeError("household scene platform unavailable")
        if entry.data["entry_type"] == "household" and entry.data.get("alexa_scenes"):
            self.hass.data["charm"]["alexa_scene_manager"] = Manager(entry.entry_id)

    async def async_unload_platforms(self, entry, platforms):
        self.unload_calls.append((entry.entry_id, tuple(platforms)))
        return True


def _hass():
    hass = SimpleNamespace(
        data={"charm": {"rooms": {
            "bar": object(), "kitchen": object(),
        }, "household": None, "household_entry_id": None}},
    )
    hass.config_entries = Entries(hass)
    return hass


def _entry(scene=True):
    return SimpleNamespace(
        entry_id="household-1",
        data={"entry_type": "household", "interface_mode": "nested",
              "household_favorites": "CBS|2.1", "alexa_scenes": scene},
        options={},
    )


def test_household_retires_old_alexa_owner_without_unloading_televisions():
    scope = _entry_functions()
    hass = _hass()
    old_manager = Manager("old-bar-entry")
    hass.data["charm"]["alexa_scene_manager"] = old_manager
    original_rooms = dict(hass.data["charm"]["rooms"])
    entry = _entry()

    async def scenario():
        assert await scope["async_setup_entry"](hass, entry)
        assert old_manager.removed == 1
        assert hass.data["charm"]["household_entry_id"] == entry.entry_id
        assert hass.data["charm"]["household"]["interface_mode"] == "nested"
        new_owner = hass.data["charm"]["alexa_scene_manager"]
        assert new_owner.entry_id == entry.entry_id
        assert new_owner.refreshed == 1
        assert hass.config_entries.setup_calls == [
            (entry.entry_id, ("scene",)),
        ]
        assert hass.data["charm"]["rooms"] == original_rooms

        assert await scope["async_unload_entry"](hass, entry)
        assert hass.config_entries.unload_calls == [
            (entry.entry_id, ("scene",)),
        ]
        assert hass.data["charm"]["household"] is None
        assert hass.data["charm"]["household_entry_id"] is None
        assert "alexa_scene_manager" not in hass.data["charm"]
        assert hass.data["charm"]["rooms"] == original_rooms

    asyncio.run(scenario())


def test_household_without_alexa_retains_all_tv_rooms_and_no_scene_manager():
    scope = _entry_functions()
    hass = _hass()
    entry = _entry(scene=False)
    asyncio.run(scope["async_setup_entry"](hass, entry))
    assert set(hass.data["charm"]["rooms"]) == {"bar", "kitchen"}
    assert "alexa_scene_manager" not in hass.data["charm"]


def test_duplicate_household_entry_is_refused():
    scope = _entry_functions()
    hass = _hass()
    first = _entry()
    asyncio.run(scope["async_setup_entry"](hass, first))
    second = SimpleNamespace(
        entry_id="other", data={"entry_type": "household"}, options={},
    )
    with pytest.raises(ValueError, match="Only one CHaRM Household"):
        asyncio.run(scope["async_setup_entry"](hass, second))


def test_household_platform_failure_rolls_back_global_state():
    scope = _entry_functions()
    hass = _hass()
    hass.config_entries.fail_forward = True
    with pytest.raises(RuntimeError, match="scene platform unavailable"):
        asyncio.run(scope["async_setup_entry"](hass, _entry()))
    assert hass.data["charm"]["household"] is None
    assert hass.data["charm"]["household_entry_id"] is None
