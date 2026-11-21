"""Apple TV HDMI/CEC playback guard unit tests (no HA instance needed)."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

FILE = Path(__file__).resolve().parents[1] / "custom_components" / "charm" / "playback_guard.py"
SPEC = spec_from_file_location("charm_playback_guard", FILE)
module = module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(module)
Guard = module.ApplePlaybackGuard


def observe(guard, state, when, active=True):
    return guard.observe(state, now=when, channels_active=active)


def test_late_pause_after_initial_play_is_detected():
    guard = Guard(monitor_seconds=20)
    assert observe(guard, "playing", 1.5) == "wait"
    assert observe(guard, "playing", 3.0) == "wait"
    assert observe(guard, "playing", 4.5) == "wait"
    # Typical AVR / Sony CEC renegotiation several seconds after video started.
    assert observe(guard, "paused", 6.0) == "wait"
    assert observe(guard, "paused", 7.5) == "resume"
    assert observe(guard, "playing", 9.0) == "wait"
    assert observe(guard, "playing", 10.5) == "wait"
    assert observe(guard, "playing", 21.5) == "wait"
    assert observe(guard, "playing", 23.0) == "success"
    assert guard.resume_count == 1


def test_never_send_play_when_already_playing():
    guard = Guard(monitor_seconds=12)
    for n in range(1, 8):
        assert observe(guard, "playing", n * 1.5) == "wait"
    assert guard.resume_count == 0
    assert observe(guard, "playing", 15.0) == "success"


def test_one_paused_read_does_not_toggle():
    guard = Guard(monitor_seconds=20)
    assert observe(guard, "paused", 1.5) == "wait"
    assert observe(guard, "playing", 3.0) == "wait"
    assert guard.resume_count == 0


def test_must_see_channels_app():
    guard = Guard(monitor_seconds=0)
    assert observe(guard, "paused", 1.5, active=False) == "wait"
    assert observe(guard, "paused", 3.0, active=False) == "wait"
    assert observe(guard, "playing", 4.5, active=False) == "wait"
    assert guard.resume_count == 0
    assert guard.first_play_at is None


def test_resume_is_rate_limited_if_state_is_stale():
    guard = Guard(monitor_seconds=0, resume_cooldown=6)
    assert observe(guard, "paused", 1.5) == "wait"
    assert observe(guard, "paused", 3.0) == "resume"
    assert observe(guard, "paused", 4.5) == "wait"
    assert observe(guard, "paused", 6.0) == "wait"
    assert observe(guard, "paused", 9.0) == "resume"
    assert observe(guard, "paused", 15.0) == "wait"
    assert observe(guard, "paused", 21.0) == "wait"
    assert guard.resume_count == 2


def test_zero_post_tune_guard_success_after_two_playing_reads():
    guard = Guard(monitor_seconds=0)
    assert observe(guard, "playing", 1.5) == "wait"
    assert observe(guard, "playing", 3.0) == "success"


def test_recovery_extends_guard_to_allow_stability():
    guard = Guard(monitor_seconds=5)
    assert observe(guard, "playing", 1.5) == "wait"
    assert observe(guard, "playing", 3.0) == "wait"  # watch until t=8
    assert observe(guard, "paused", 7.5) == "wait"
    assert observe(guard, "paused", 9.0) == "resume"  # extend until t=15
    assert observe(guard, "playing", 10.5) == "wait"
    assert observe(guard, "playing", 12.0) == "wait"
    assert observe(guard, "playing", 15.0) == "success"


def test_guards_are_room_local():
    media_room = Guard(monitor_seconds=20)
    guest_room = Guard(monitor_seconds=0)
    assert observe(media_room, "playing", 1.5) == "wait"
    assert observe(media_room, "playing", 3.0) == "wait"
    assert observe(guest_room, "playing", 1.5) == "wait"
    assert observe(guest_room, "playing", 3.0) == "success"
    assert media_room.resume_count == guest_room.resume_count == 0
