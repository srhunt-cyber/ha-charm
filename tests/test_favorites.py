"""Unit tests independent of Home Assistant runtime."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import pytest

PATH = Path(__file__).resolve().parents[1] / "custom_components" / "charm" / "favorites.py"
SPEC = spec_from_file_location("charm_favorites", PATH)
module = module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(module)


def test_favorites_order_and_decimal():
    assert module.parse_favorites("CBS|2.1\nESPN|9068\n") == [
        {"name": "CBS", "number": "2.1"},
        {"name": "ESPN", "number": "9068"},
    ]


def test_per_room_favorites_can_differ():
    assert module.parse_favorites("News|6073") != module.parse_favorites("Kids|7.1")


@pytest.mark.parametrize("bad", ["", "News", "News|1|2", "News|../../etc/passwd", "A|2.1\nB|2.1"])
def test_bad_favorites_rejected(bad):
    if not bad:
        assert module.parse_favorites(bad) == []
    else:
        with pytest.raises(ValueError):
            module.parse_favorites(bad)


@pytest.mark.parametrize("number", ["2.1", "6073", "0", "100000.123"])
def test_channel_numbers(number):
    assert module.normalize_channel(number) == number


@pytest.mark.parametrize("bad", ["2/../admin", "abc", "12.3456", "1/2", "-7"])
def test_channel_injection_rejected(bad):
    with pytest.raises(ValueError):
        module.normalize_channel(bad)


def test_private_ip_only():
    assert module.normalize_client_ip("192.168.1.207") == "192.168.1.207"
    assert module.channels_url("192.168.1.207") == "http://192.168.1.207:57000/api"


@pytest.mark.parametrize("bad", ["8.8.8.8", "127.0.0.1", "http://192.168.1.1", "not-an-ip"])
def test_non_lan_ips_rejected(bad):
    with pytest.raises(ValueError):
        module.normalize_client_ip(bad)
