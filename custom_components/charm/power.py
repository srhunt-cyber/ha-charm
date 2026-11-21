"""Power-state interpretation without importing Home Assistant."""

from __future__ import annotations

ON_STATES = frozenset({"on", "playing", "paused", "idle", "buffering"})
OFF_STATES = frozenset({"off", "standby"})
MISSING_STATES = frozenset({"unknown", "unavailable", None})


def observed_power(
    state: str | None, *, unavailable_is_off: bool = False
) -> bool | None:
    """Return True/False only if a trustworthy state is available.

    'unavailable means off' is an opt-in policy for TV integrations that
    actually disconnect when switched off.
    """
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
    """Resolve known and last-commanded state without conflating them."""
    if mode == "observed":
        return observed
    if mode == "inferred":
        return inferred
    if mode == "hybrid":
        return observed if observed is not None else inferred
    raise ValueError(f"Unsupported power mode: {mode}")
