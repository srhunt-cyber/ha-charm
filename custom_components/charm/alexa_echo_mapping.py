"""Validation for optional Alexa/Echo source-to-CHaRM-room assignments.

The selection only stores per-room ownership. In the observe-only alpha,
no Echo event starts a TV action and no legacy router is changed.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from typing import Any

ECHO_VOICE_EVENT = re.compile(r"^event\.[a-z0-9_]+_voice_event$")


def validate_echo_assignments(
    selected: Any,
    others: Iterable[Any],
    platforms: Mapping[str, str | None],
) -> str | None:
    """Return a localized HA form error key or None.

    Only Alexa Devices-owned voice events may be bound, and an Echo can
    belong to at most one CHaRM room, even if the source room differs
    from the existing production Alexa router (which is untouched).
    """
    if selected is None or selected == "":
        selected = []
    if not isinstance(selected, (list, tuple)):
        return "alexa_echo_invalid"
    if len(selected) != len(set(v for v in selected if isinstance(v, str))):
        return "alexa_echo_duplicate_selection"

    for entity_id in selected:
        if (
            not isinstance(entity_id, str)
            or not ECHO_VOICE_EVENT.fullmatch(entity_id)
            or platforms.get(entity_id) != "alexa_devices"
        ):
            return "alexa_echo_invalid"

    selected_ids = set(selected)
    for other in others:
        if isinstance(other, (list, tuple)) and any(
            entity_id in selected_ids for entity_id in other
            if isinstance(entity_id, str)
        ):
            return "alexa_echo_already_assigned"
    return None
