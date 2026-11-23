"""Echo-to-room GUI assignment validation independent of HA runtime."""

import importlib.util
import sys
from pathlib import Path

PATH = (
    Path(__file__).resolve().parents[1]
    / "custom_components" / "charm" / "alexa_echo_mapping.py"
)
SPEC = importlib.util.spec_from_file_location("charm_alexa_echo_mapping", PATH)
mapping = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = mapping
SPEC.loader.exec_module(mapping)


def test_office_echo_may_be_assigned_to_bar_without_other_echo_changes():
    selected = ["event.office_echo_voice_event"]
    owners = {"event.office_echo_voice_event": "alexa_devices"}
    others = [
        ["event.alexa_family_room_voice_event"],
        ["event.media_room_echo_voice_event"],
        ["event.walkout_echo_voice_event"],
    ]
    assert mapping.validate_echo_assignments(selected, others, owners) is None


def test_multiple_distinct_echoes_can_target_one_room():
    chosen = ["event.office_echo_voice_event", "event.florence_studio_voice_event"]
    owners = {name: "alexa_devices" for name in chosen}
    assert mapping.validate_echo_assignments(chosen, [], owners) is None


def test_reject_reuse_of_same_echo_for_two_rooms():
    echo = "event.office_echo_voice_event"
    assert mapping.validate_echo_assignments(
        [echo], [[echo]], {echo: "alexa_devices"}
    ) == "alexa_echo_already_assigned"


def test_duplicate_selection_in_same_room_is_rejected():
    echo = "event.office_echo_voice_event"
    assert mapping.validate_echo_assignments(
        [echo, echo], [], {echo: "alexa_devices"}
    ) == "alexa_echo_duplicate_selection"


def test_reject_non_voice_event_or_wrong_integration_or_unregistered_entity():
    for name, owner in [
        ("media_player.office_echo", "alexa_devices"),
        ("event.office_echo_voice_event", "other"),
        ("event.office_echo_voice_event", None),
        ("event.unrelated_event", "alexa_devices"),
    ]:
        assert mapping.validate_echo_assignments(
            [name], [], {name: owner}
        ) == "alexa_echo_invalid"


def test_empty_or_unset_mapping_does_not_require_alexa():
    assert mapping.validate_echo_assignments([], [], {}) is None
    assert mapping.validate_echo_assignments(None, [], {}) is None
    assert mapping.validate_echo_assignments("", [], {}) is None


def test_wrong_selector_type_is_rejected():
    assert mapping.validate_echo_assignments(
        "event.office_echo_voice_event", [], {}
    ) == "alexa_echo_invalid"
