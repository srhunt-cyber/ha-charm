"""Pure power-state policy: differentiate observed from inferred."""

from __future__ import annotations

ON_STATES = frozenset({"on", "playing", "paused", "idle", "buffering"})
OFF_STATES = frozenset({"off", "standby"})


def observed_power(
    state: str | None, *, unavailable_is_off: bool = False
) -> bool | None:
    if state in ON_STATES:
        return True
    if state in OFF_STATES:
        return False
    if state == "unavailable" and unavailable_is_off:
        return False
    return None


def resolved_power(
    mode: str, observed: bool | None, inferred: bool | None
) -> bool | None:
    if mode == "observed":
        return observed
    if mode == "inferred":
        return inferred
    if mode == "hybrid":
        return observed if observed is not None else inferred
    raise ValueError(f"Invalid power mode: {mode}")


def power_quality(mode: str, observed: bool | None, inferred: bool | None) -> str:
    """Quality is for presentation, not another hardware measurement."""
    if mode == "observed":
        return "observed" if observed is not None else "unknown"
    if mode == "inferred":
        return "inferred" if inferred is not None else "unknown"
    if observed is not None:
        return "observed"
    if inferred is not None:
        return "inferred"
    return "unknown"
