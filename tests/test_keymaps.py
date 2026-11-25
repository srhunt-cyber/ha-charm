"""Platform-neutral key names map to native HA remote commands."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import pytest

PATH = Path(__file__).resolve().parents[1] / "custom_components" / "charm" / "keymaps.py"
SPEC = spec_from_file_location("charm_keymaps", PATH)
module = module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(module)


@pytest.mark.parametrize(("platform", "key", "expected"), [
    ("apple_tv", "home", "home"),
    ("apple_tv", "back", "menu"),
    ("android_tv", "select", "DPAD_CENTER"),
    ("android_tv", "channel_up", "CHANNEL_UP"),
    ("android_tv", "play_pause", "MEDIA_PLAY_PAUSE"),
])
def test_translate(platform, key, expected):
    assert module.translate(platform, key) == expected


def test_unknown_key_not_passed_to_remote():
    with pytest.raises(ValueError):
        module.translate("android_tv", "reboot")


@pytest.mark.parametrize(("key", "expected"), [
    ("up", "Up"),
    ("select", "Confirm"),
    ("back", "Return"),
    ("home", "Home"),
    ("skip_backward", "Rewind"),
])
def test_sony_bravia_remote_commands(key, expected):
    assert module.translate("sony_bravia", key) == expected


def test_integrated_android_remote_commands():
    assert module.translate("integrated_android_tv", "up") == "DPAD_UP"
