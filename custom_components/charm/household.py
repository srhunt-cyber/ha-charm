"""Pure shared CHaRM configuration helpers, independent of HA runtime.

A household config entry is optional for compatibility. Existing rooms
remain custom until the user explicitly chooses to inherit the shared list.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from .const import (
    CONF_ENTRY_TYPE, ENTRY_HOUSEHOLD, CONF_FAVORITES,
    CONF_FAVORITES_MODE, CONF_HOUSEHOLD_FAVORITES, CONF_INTERFACE_MODE,
    CONF_ROOM_ORDER, FAVORITES_CUSTOM, FAVORITES_INHERIT,
    INTERFACE_AUTO, INTERFACE_MODES,
)
from .favorites import parse_favorites


def is_household_entry(entry: Any) -> bool:
    return entry.data.get(CONF_ENTRY_TYPE) == ENTRY_HOUSEHOLD


def household_defaults() -> dict[str, Any]:
    return {
        CONF_INTERFACE_MODE: INTERFACE_AUTO,
        CONF_HOUSEHOLD_FAVORITES: "",
        CONF_ROOM_ORDER: "",
        "alexa_scenes": False,
        "directv_enabled": False,
        "xfinity_enabled": False,
        "favorites_position": "top",
    }


def public_household_settings(data: Mapping[str, Any] | None) -> dict[str, Any]:
    """Return only non-sensitive, useful UI configuration."""
    src = data or {}
    mode = src.get(CONF_INTERFACE_MODE, INTERFACE_AUTO)
    return {
        CONF_INTERFACE_MODE: mode if mode in INTERFACE_MODES else INTERFACE_AUTO,
        "configured": bool(src),
        "favorites_position": "top" if src.get("favorites_position") == "top" else "bottom",
    }


def room_favorites_mode(room_config: Mapping[str, Any]) -> str:
    """Legacy rooms remain custom even after first household creation."""
    value = room_config.get(CONF_FAVORITES_MODE, FAVORITES_CUSTOM)
    return value if value in (FAVORITES_INHERIT, FAVORITES_CUSTOM, "extend") else FAVORITES_CUSTOM


def effective_favorites(
    room_config: Mapping[str, Any],
    household: Mapping[str, Any] | None = None,
) -> list[dict[str, str]]:
    def shared_favorites():
        return [item for item in parse_favorites((household or {}).get(CONF_HOUSEHOLD_FAVORITES, ""))
                if not item["number"].startswith("app:")]
    if room_favorites_mode(room_config) == FAVORITES_INHERIT:
        return shared_favorites()
    own = parse_favorites(room_config.get(CONF_FAVORITES, ""))
    if room_favorites_mode(room_config) == "extend":
        shared = shared_favorites()
        seen = {item["number"] for item in shared}
        return shared + [item for item in own if item["number"] not in seen]
    return own


def room_order_ids(room_order: str | None) -> tuple[str, ...]:
    """Editable comma/newline-separated slug IDs, stable and duplicate-free."""
    seen: set[str] = set()
    result: list[str] = []
    for part in str(room_order or "").replace(",", "\n").splitlines():
        key = part.strip().lower().replace(" ", "_")
        if key and key not in seen:
            seen.add(key)
            result.append(key)
    return tuple(result)


def ordered_rooms(rooms: Mapping[str, Any], order: str | None) -> list[Any]:
    """Pinned IDs first; others alphabetical. Unknown IDs are harmless."""
    pinned = room_order_ids(order)
    positions = {room_id: index for index, room_id in enumerate(pinned)}
    return sorted(
        rooms.values(),
        key=lambda room: (
            0 if room.room_id in positions else 1,
            positions.get(room.room_id, 0),
            room.name.casefold(),
        ),
    )
