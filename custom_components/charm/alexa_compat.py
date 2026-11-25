"""Compatibility adapter for existing Alexa Routines invoking script.alexa_tv_*.

The 32 legacy YAML scripts can be replaced by wrappers calling the
charm.legacy_voice service. No old router, existing Routine, or Alexa entity
name is required. The forwarded intent uses the SAME AlexaVoiceRouter as
native CHaRM scenes, not a second room attribution implementation.

This adapter contains no household channels or device IDs. Wrapper YAML
supplies the historical channel as fallback. A CHaRM room favorite with the
same name overrides that fallback for its room.
"""
from __future__ import annotations

from hashlib import sha256
from typing import Any

from .alexa_catalog import VoiceIntent, build_voice_catalog
from .favorites import normalize_channel

CONTROL_ACTIONS = frozenset((
    "tv_on", "tv_off", "volume_up", "volume_down", "mute", "guide",
    "channel_up", "channel_down", "play", "pause", "skip_backward",
    "skip_forward", "home", "back", "up", "down", "left", "right",
    "select", "app_netflix", "app_prime_video",
))
ALLOWED_ACTIONS = CONTROL_ACTIONS | {"tune"}


def legacy_voice_intent(
    command: str, channel: str, favorite: str, rooms: dict[str, Any]
) -> VoiceIntent:
    """Build a canonical intent for the shared Echo-aware CHaRM router.

    A legacy global channel (e.g. 6073) remains the default for every room
    that previously used that same global mapping; rooms may override it
    through their independently configured CHaRM favorite.
    """
    if command not in ALLOWED_ACTIONS:
        raise ValueError(f"Unsupported legacy voice command {command!r}")
    if command != "tune":
        if channel or favorite:
            raise ValueError("Channel and favorite are only valid for tune")
        return VoiceIntent(
            key=f"legacy_{command}",
            name=f"CHaRM legacy {command.replace('_', ' ')}",
            kind="control",
            action=command,
        )
    # Some Cloud exposures outlive their original YAML script definition.
    # With no historical numeric channel, resolve ONLY a matching CHaRM
    # room favorite. Never invent a number for such migrated routines.
    number = normalize_channel(channel) if channel else ""
    if not number and not favorite.strip():
        raise ValueError("Legacy tune needs a channel or CHaRM favorite name")
    label = " ".join(favorite.split()).casefold()
    # Reuse the native scene catalog so an old exposed Routine with no
    # historical channel (e.g., Food Network) also inherits a unique
    # favorite from ANY room. Explicit room overrides still win.
    catalog, _ = build_voice_catalog(rooms) if label else ([], ())
    inherited = next((
        dict(intent.room_channels) for intent in catalog
        if intent.kind == "favorite"
        and " ".join(intent.name.removeprefix("CHaRM Watch ").split()).casefold() == label
    ), {})
    selections = []
    for room_id, room in sorted(rooms.items()):
        room_number = number or inherited.get(room_id, "")
        if label:
            matches = {
                fav["number"] for fav in room.favorites
                if " ".join(fav["name"].split()).casefold() == label
            }
            if len(matches) > 1:
                # Different values for the same favorite name in a room are
                # ambiguous. Exclude this room rather than choose at random.
                continue
            if matches:
                room_number = next(iter(matches))
        if room_number:
            selections.append((room_id, room_number))
    if not selections:
        raise ValueError(
            f"No CHaRM room can resolve favorite {favorite!r}; "
            "configure that favorite in a CHaRM room before using this routine"
        )
    key = sha256(f"{label}|{number}".encode("utf-8")).hexdigest()[:16]
    return VoiceIntent(
        key=f"legacy_tune_{key}",
        name=f"CHaRM legacy watch {favorite or number}",
        kind="favorite", action="tune",
        room_channels=tuple(selections),
    )
