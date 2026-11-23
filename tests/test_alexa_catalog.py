"""Offline tests for safe, global Alexa scene inventory."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from types import SimpleNamespace

PATH = Path(__file__).resolve().parents[1] / "custom_components" / "charm" / "alexa_catalog.py"
SPEC = spec_from_file_location("charm_alexa_catalog", PATH)
module = module_from_spec(SPEC)
assert SPEC and SPEC.loader
import sys
sys.modules[SPEC.name] = module
SPEC.loader.exec_module(module)


def room(favorites):
    return SimpleNamespace(favorites=favorites)


def test_legacy_parity_control_scenes_with_no_rooms():
    entries, conflicts = module.build_voice_catalog({})
    assert conflicts == ()
    assert len(entries) == 21
    assert [entry.name for entry in entries[:6]] == [
        "CHaRM TV On", "CHaRM TV Off",
        "CHaRM Volume Up", "CHaRM Volume Down",
        "CHaRM Pause TV", "CHaRM Play TV",
    ]
    assert "CHaRM Channels Guide" in [entry.name for entry in entries]
    assert "CHaRM Channel Up" in [entry.name for entry in entries]


def test_one_global_favorite_per_name_across_rooms_with_distinct_numbers():
    rooms = {
        "bar": room([{"name": "NBC 5", "number": "5.1"}]),
        "kitchen": room([{"name": "nbc   5", "number": "505"}]),
        "master": room([{"name": "Fox News", "number": "6073"}]),
    }
    entries, conflicts = module.build_voice_catalog(rooms)
    assert conflicts == ()
    assert len(entries) == 23
    nbc = next(entry for entry in entries if entry.name == "CHaRM Watch NBC 5")
    assert nbc.room_channels == (("bar", "5.1"), ("kitchen", "505"))
    assert nbc.action == "tune"
    assert all(entry.kind == "control" for entry in entries[-21:])


def test_stable_identity_when_rooms_reordered_or_favorite_label_case_changes():
    a, _ = module.build_voice_catalog({
        "bar": room([{"name": "NBC 5", "number": "5.1"}]),
        "kitchen": room([{"name": "nbc 5", "number": "5.1"}]),
    })
    b, _ = module.build_voice_catalog({
        "kitchen": room([{"name": "nbc 5", "number": "5.1"}]),
        "bar": room([{"name": "NBC 5", "number": "5.1"}]),
    })
    assert a == b
    assert a[0].key.startswith("favorite_")


def test_same_room_ambiguous_favorite_is_not_exposed():
    intents, conflicts = module.build_voice_catalog({
        "bar": room([
            {"name": "NBC", "number": "5.1"},
            {"name": "nbc", "number": "505"},
            {"name": "CBS", "number": "2.1"},
        ])
    })
    assert conflicts == ("nbc",)
    assert "CHaRM Watch NBC" not in [intent.name for intent in intents]
    assert "CHaRM Watch CBS" in [intent.name for intent in intents]
