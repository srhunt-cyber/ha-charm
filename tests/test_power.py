"""Pure power-policy unit tests."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

MODULE = Path(__file__).resolve().parents[1] / "custom_components" / "charm" / "power.py"
SPEC = spec_from_file_location("charm_power", MODULE)
module = module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(module)


def test_unavailable_requires_opt_in() -> None:
    assert module.observed_power("unavailable") is None
    assert module.observed_power("unavailable", unavailable_is_off=True) is False


def test_known_state_wins_hybrid() -> None:
    assert module.resolved_power("hybrid", False, True) is False
    assert module.resolved_power("hybrid", None, True) is True


def test_inferred_stays_unknown_until_command() -> None:
    assert module.resolved_power("inferred", True, None) is None


def test_observed_does_not_use_inference() -> None:
    assert module.resolved_power("observed", None, False) is None
