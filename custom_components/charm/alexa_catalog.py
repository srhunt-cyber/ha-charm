"""Pure Alexa scene catalog: one global intent per favorite label.

No Home Assistant import; deterministic across room start order.
This builds an inventory, not a TV router. Scene activation is observe-only.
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


def build_voice_catalog(rooms: Mapping[str, object]) -> tuple[list[VoiceIntent], tuple[str, ...]]:
    """Deduplicate favorites across rooms, plus six global control scenes.

    The same favorite name may have a different channel per room. We retain
    that mapping for a future Echo-aware router; **no default room is picked**.

    Ambiguous duplicate favorite names within the SAME room are excluded
    rather than risk routing a request to an arbitrary channel.
    """
    names: dict[str, str] = {}
    by_name: dict[str, dict[str, str]] = {}
    conflicting: set[str] = set()
    for room_id, room in sorted(rooms.items()):
        for favorite in room.favorites:
            label = " ".join(favorite["name"].split())
            number = favorite["number"]
            folded = _name_key(label)
            if not folded:
                continue
            names.setdefault(folded, label)
            destinations = by_name.setdefault(folded, {})
            if room_id in destinations and destinations[room_id] != number:
                conflicting.add(folded)
            else:
                destinations[room_id] = number

    intents: list[VoiceIntent] = []
    for folded in sorted(by_name):
        if folded in conflicting:
            continue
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
