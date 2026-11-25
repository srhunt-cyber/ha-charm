"""Legacy Alexa Routine -> native CHaRM adapter behavior (no HA runtime)."""
from __future__ import annotations
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import types
import pytest

ROOT = Path(__file__).resolve().parents[1] / "custom_components" / "charm"
PACKAGE = "charm_legacy_voice_test"
pkg = types.ModuleType(PACKAGE)
pkg.__path__ = [str(ROOT)]
sys.modules[PACKAGE] = pkg

def _load(module_name: str):
    name = f"{PACKAGE}.{module_name}"
    path = ROOT / f"{module_name}.py"
    spec = spec_from_file_location(name, path)
    obj = module_from_spec(spec)
    sys.modules[name] = obj
    assert spec and spec.loader
    spec.loader.exec_module(obj)
    return obj

_load("favorites")
_load("alexa_catalog")
compat = _load("alexa_compat")


def _room(*pairs):
    return types.SimpleNamespace(
        favorites=[{"name": name, "number": number} for name, number in pairs]
    )


def test_legacy_cbs_uses_room_specific_favorite_and_global_fallback():
    intent = compat.legacy_voice_intent(
        "tune", "2.1", "CBS",
        {"bar": _room(("CBS", "2.1")),
         "family_room": _room(("CBS", "202")),
         "guest": _room(("NBC", "5.1"))},
    )
    assert intent.action == "tune"
    assert intent.kind == "favorite"
    assert dict(intent.room_channels) == {
        "bar": "2.1", "family_room": "202", "guest": "2.1",
    }


@pytest.mark.parametrize("command", sorted(compat.CONTROL_ACTIONS))
def test_all_legacy_control_commands_use_native_charm_intents(command):
    intent = compat.legacy_voice_intent(command, "", "", {"bar": _room()})
    assert intent.kind == "control"
    assert intent.action == command
    assert intent.room_channels == ()


def test_invalid_channel_and_ambiguous_room_favorite_fail_closed():
    with pytest.raises(ValueError):
        compat.legacy_voice_intent("tune", "DROP TABLE", "CBS", {})
    with pytest.raises(ValueError):
        compat.legacy_voice_intent("fake_command", "", "", {})
    intent = compat.legacy_voice_intent(
        "tune", "2.1", "CBS", {
            "bar": _room(("CBS", "2.1"), ("cbs", "202")),
            "family": _room(("CBS", "2.1")),
        }
    )
    assert dict(intent.room_channels) == {"family": "2.1"}


def test_voice_action_with_channel_is_rejected():
    with pytest.raises(ValueError, match="only valid for tune"):
        compat.legacy_voice_intent("pause", "2.1", "", {})



def test_exposed_food_network_script_requires_actual_charm_favorite():
    intent = compat.legacy_voice_intent(
        "tune", "", "Food Network",
        {"bar": _room(("CBS", "2.1")),
         "kitchen": _room(("Food Network", "6105"))},
    )
    assert dict(intent.room_channels) == {"bar": "6105", "kitchen": "6105"}
    with pytest.raises(ValueError, match="No CHaRM room can resolve favorite"):
        compat.legacy_voice_intent("tune", "", "Food Network", {
            "bar": _room(("CBS", "2.1")),
        })



def test_legacy_alias_uses_local_numbers_when_same_name_differs():
    intent = compat.legacy_voice_intent(
        "tune", "", "ESPN",
        {"bar": _room(("ESPN", "9068")),
         "vacation": _room(("ESPN", "206")),
         "guest": _room(("CBS", "2.1"))},
    )
    assert dict(intent.room_channels) == {
        "bar": "9068", "vacation": "206",
    }


def test_legacy_alias_inherits_unique_favorite_regardless_of_whitespace():
    intent = compat.legacy_voice_intent(
        "tune", "", "Food Network",
        {"bar": _room(("CBS", "2.1")),
         "kitchen": _room(("Food   Network", "6102"))},
    )
    assert dict(intent.room_channels) == {
        "bar": "6102", "kitchen": "6102",
    }
