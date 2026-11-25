"""Power policy and the distinction between inferred/observed."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / "custom_components" / "charm" / "power.py"
SPEC = spec_from_file_location("charm_power", PATH)
module = module_from_spec(SPEC)
assert SPEC and SPEC.loader
SPEC.loader.exec_module(module)


def test_unavailable_unknown_by_default():
    assert module.observed_power("unavailable") is None


def test_explicit_unavailable_is_off():
    assert module.observed_power("unavailable", unavailable_is_off=True) is False


def test_known_state_wins_hybrid():
    assert module.resolved_power("hybrid", False, True) is False
    assert module.power_quality("hybrid", False, True) == "observed"


def test_inferred_fallback():
    assert module.resolved_power("hybrid", None, True) is True
    assert module.power_quality("hybrid", None, True) == "inferred"


def test_inferred_unknown_on_startup():
    assert module.resolved_power("inferred", True, None) is None
    assert module.power_quality("inferred", True, None) == "unknown"


def test_observed_never_falls_back():
    assert module.resolved_power("observed", None, False) is None
