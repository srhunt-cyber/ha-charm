"""Pure Alexa scene catalog: one global intent per favorite label.

No Home Assistant import; deterministic across room start order.
The public catalog is the union of each room's favorites, independent of
which favorites are displayed on any particular room's dashboard.
"""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
from collections.abc import Mapping


@dataclass(frozen=True)
class VoiceIntent:
    key: str
    name: str
    kind: str
    action: str
    room_channels: tuple[tuple[str, str], ...] = ()


CONTROL_ACTIONS: tuple[tuple[str, str], ...] = (
    # Keep these six existing scene keys/names stable for Alexa discovery.
    ("tv_on", "TV On"),
    ("tv_off", "TV Off"),
    ("volume_up", "Volume Up"),
    ("volume_down", "Volume Down"),
    ("pause", "Pause TV"),
    ("play", "Play TV"),
    # Parity with the existing 32 exposed TV command scripts.
    ("mute", "Toggle Mute"),
    ("guide", "Channels Guide"),
    ("channel_up", "Channel Up"),
    ("channel_down", "Channel Down"),
    ("skip_backward", "Skip Back"),
    ("skip_forward", "Skip Forward"),
    ("home", "Home"),
    ("back", "Back"),
    ("up", "Up Arrow"),
    ("down", "Down Arrow"),
    ("left", "Left Arrow"),
    ("right", "Right Arrow"),
    ("select", "Select"),
    ("app_netflix", "Netflix"),
    ("app_prime_video", "Prime Video"),
)

def _name_key(name: str) -> str:
    """Collapse case and whitespace so one favorite creates one scene."""
    return " ".join(name.split()).casefold()


def build_voice_catalog(
    rooms: Mapping[str, object],
    household_favorites: list[dict[str, str]] | None = None,
) -> tuple[list[VoiceIntent], tuple[str, ...]]:
    """Build one household Alexa scene per name, plus control scenes.

    Each room's displayed favorites remain independent. Alexa gets the
    union across rooms. If all occurrences of a favorite use one channel,
    make it routable from ANY mapped Echo, even if that room does not show
    the favorite on its panel. Explicit room overrides always win.

    When the same name has multiple channel numbers, only rooms with an
    explicit mapping can tune it; an unmapped room has no safe fallback.
    Ambiguous duplicate names within one room are never published.
    """
    names: dict[str, str] = {}
    by_name: dict[str, dict[str, str]] = {}
    conflicting: set[str] = set()
    explicit_room_numbers: dict[str, dict[str, str]] = {}
    # Shared favorites are available to Alexa on every mapped room,
    # including rooms using custom dashboard favorites. An explicitly
    # matching room favorite wins if its channel number differs.
    for favorite in household_favorites or []:
        label = " ".join(favorite["name"].split())
        folded = _name_key(label)
        if not folded:
            continue
        names.setdefault(folded, label)
        destinations = by_name.setdefault(folded, {})
        for room_id in sorted(rooms):
            destinations.setdefault(room_id, favorite["number"])
    for room_id, room in sorted(rooms.items()):
        for favorite in room.favorites:
            label = " ".join(favorite["name"].split())
            number = favorite["number"]
            folded = _name_key(label)
            if not folded:
                continue
            names.setdefault(folded, label)
            destinations = by_name.setdefault(folded, {})
            if room_id in explicit_room_numbers.get(folded, {}) and (
                explicit_room_numbers[folded][room_id] != number
            ):
                conflicting.add(folded)
            else:
                # Shared defaults are overridden by explicit per-room tuning.
                destinations[room_id] = number
                explicit_room_numbers.setdefault(folded, {})[room_id] = number

    intents: list[VoiceIntent] = []
    for folded in sorted(by_name):
        if folded in conflicting:
            continue
        destinations = by_name[folded]
        # A single known number is a household-wide Alexa fallback, NOT a
        # change to any other room's displayed favorites.
        numbers = set(destinations.values())
        if len(numbers) == 1:
            default_number = next(iter(numbers))
            for room_id in sorted(rooms):
                destinations.setdefault(room_id, default_number)
        # Different numbers for one name are resolved solely by explicit
        # per-room mappings. Never pick one based on publisher/order.
        digest = sha256(folded.encode("utf-8")).hexdigest()[:16]
        intents.append(VoiceIntent(
            key=f"favorite_{digest}",
            name=f"CHaRM Watch {names[folded]}",
            kind="favorite",
            action="tune",
            room_channels=tuple(sorted(by_name[folded].items())),
        ))
    for action, title in CONTROL_ACTIONS:
        intents.append(VoiceIntent(
            key=f"control_{action}",
            name=f"CHaRM {title}",
            kind="control",
            action=action,
        ))
    return intents, tuple(sorted(conflicting))
