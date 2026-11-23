"""Offline scene publisher tests: no TV services may be invoked."""

from __future__ import annotations

import asyncio
import importlib
import sys
import types
from pathlib import Path


class DummyScene:
    hass = None

    def async_write_ha_state(self):
        self.write_count = getattr(self, "write_count", 0) + 1

    async def async_remove(self):
        self.removed = True


class DummyBus:
    def __init__(self):
        self.events = []

    def async_fire(self, event_type, data):
        self.events.append((event_type, data))


class DummyHass:
    def __init__(self, rooms=None):
        self.data = {"charm": {"rooms": rooms or {}}}
        self.bus = DummyBus()
        self.service_calls = []


def _load_scene():
    root = Path(__file__).resolve().parents[1] / "custom_components" / "charm"
    package_name = "charm_offline_voice_scenes"
    pkg = types.ModuleType(package_name)
    pkg.__path__ = [str(root)]
    sys.modules[package_name] = pkg

    home = types.ModuleType("homeassistant")
    home.__path__ = []
    components = types.ModuleType("homeassistant.components")
    components.__path__ = []
    scene_mod = types.ModuleType("homeassistant.components.scene")
    scene_mod.Scene = DummyScene
    config_entries = types.ModuleType("homeassistant.config_entries")
    config_entries.ConfigEntry = object
    core = types.ModuleType("homeassistant.core")
    core.HomeAssistant = DummyHass
    helpers = types.ModuleType("homeassistant.helpers")
    helpers.__path__ = []
    platform = types.ModuleType("homeassistant.helpers.entity_platform")
    platform.AddEntitiesCallback = object
    registry = types.ModuleType("homeassistant.helpers.entity_registry")
    registry.async_get = lambda hass: types.SimpleNamespace(entities={})
    storage = types.ModuleType("homeassistant.helpers.storage")
    class Store:
        def __init__(self, *args): pass
        async def async_load(self): return None
        async def async_save(self, data): pass
    storage.Store = Store
    util = types.ModuleType("homeassistant.util")
    util.__path__ = []
    dt = types.ModuleType("homeassistant.util.dt")
    from datetime import datetime
    dt.parse_datetime = datetime.fromisoformat

    for m in (home, components, scene_mod, config_entries, core, helpers,
              platform, registry, storage, util, dt):
        sys.modules[m.__name__] = m

    return importlib.import_module(package_name + ".scene")


def _room(*favorite_specs):
    return types.SimpleNamespace(
        favorites=[{"name": name, "number": number} for name, number in favorite_specs],
        config={},
    )


def test_default_scene_platform_does_not_create_any_entities():
    scene = _load_scene()
    hass = DummyHass({"bar": _room(("NBC 5", "5.1"))})
    added = []
    entry = types.SimpleNamespace(entry_id="bar", data={}, options={})
    asyncio.run(scene.async_setup_entry(hass, entry, added.extend))
    assert added == []
    assert "alexa_scene_manager" not in hass.data["charm"]


def test_one_opted_in_publisher_creates_six_controls_plus_global_favorites():
    scene = _load_scene()
    hass = DummyHass({
        "bar": _room(("NBC 5", "5.1"), ("CBS 2", "2.1")),
        "kitchen": _room(("NBC 5", "505")),
    })
    added = []
    entry = types.SimpleNamespace(entry_id="bar", data={"alexa_scenes": True}, options={})
    asyncio.run(scene.async_setup_entry(
        hass, entry, lambda entities: [
            setattr(entity, "hass", hass) or added.append(entity)
            for entity in entities
        ]
    ))
    assert len(added) == 23
    assert len({a._attr_unique_id for a in added}) == 23
    nbc = next(a for a in added if a._attr_name == "CHaRM Watch NBC 5")
    assert nbc.extra_state_attributes["charm_room_channels"] == {
        "bar": "5.1",
        "kitchen": "505",
    }
    assert nbc.extra_state_attributes["charm_voice_phase"] == "observe_only"


def test_scene_activation_emits_observation_only_and_never_calls_tv():
    scene = _load_scene()
    hass = DummyHass({"bar": _room(("CBS 2", "2.1"))})
    added = []
    entry = types.SimpleNamespace(entry_id="bar", data={}, options={"alexa_scenes": True})
    async def run():
        await scene.async_setup_entry(
            hass, entry,
            lambda entities: [
                setattr(entity, "hass", hass) or added.append(entity)
                for entity in entities
            ],
        )
        favor = next(a for a in added if a.intent.kind == "favorite")
        control = next(a for a in added if a.intent.action == "tv_off")
        await favor.async_activate()
        await control.async_activate()
    asyncio.run(run())
    assert [typ for typ, _ in hass.bus.events] == [
        "charm_alexa_intent_observed",
        "charm_alexa_intent_observed",
    ]
    assert hass.bus.events[0][1]["room_channels"] == {"bar": "2.1"}
    assert hass.bus.events[1][1]["room_channels"] == {}
    assert hass.service_calls == []


def test_second_publisher_is_ignored_and_refresh_tracks_room_changes():
    scene = _load_scene()
    hass = DummyHass({"bar": _room(("NBC 5", "5.1"))})
    added = []
    def add(entities):
        for entity in entities:
            entity.hass = hass
            added.append(entity)
    first = types.SimpleNamespace(entry_id="first", data={"alexa_scenes": True}, options={})
    second = types.SimpleNamespace(entry_id="second", data={"alexa_scenes": True}, options={})
    async def run():
        await scene.async_setup_entry(hass, first, add)
        await scene.async_setup_entry(hass, second, add)
        initial = len(added)
        assert initial == 22
        hass.data["charm"]["rooms"]["kitchen"] = _room(("NBC 5", "505"), ("CBS 2", "2.1"))
        await hass.data["charm"]["alexa_scene_manager"].async_refresh()
        assert len(added) == 23
        nbc = next(entity for entity in added if entity._attr_name == "CHaRM Watch NBC 5")
        assert nbc.extra_state_attributes["charm_room_channels"] == {
            "bar": "5.1", "kitchen": "505"
        }
        hass.data["charm"]["rooms"]["kitchen"] = _room(("NBC 5", "505"))
        await hass.data["charm"]["alexa_scene_manager"].async_refresh()
        cbs = next(entity for entity in added if entity._attr_name == "CHaRM Watch CBS 2")
        assert cbs.removed
    asyncio.run(run())
