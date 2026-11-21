"""Offline unit tests. Run with: python -m pytest tests/"""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import pytest

MODULE = Path(__file__).resolve().parents[1] / "custom_components" / "charm" / "keymaps.py"
SPEC = spec_from_file_location("charm_keymaps", MODULE)
module = module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(module)


@pytest.mark.parametrize(
    ("platform", "key", "expected"),
    [
        ("apple_tv", "home", "home"),
        ("apple_tv", "back", "menu"),
        ("android_tv", "select", "DPAD_CENTER"),
        ("android_tv", "channel_up", "CHANNEL_UP"),
        ("android_tv", "play_pause", "MEDIA_PLAY_PAUSE"),
    ],
)
def test_translate(platform: str, key: str, expected: str) -> None:
    assert module.translate(platform, key) == expected


def test_bad_key_rejected() -> None:
    with pytest.raises(ValueError):
        module.translate("apple_tv", "reboot_all")
