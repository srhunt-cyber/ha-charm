"""Read-only multiroom metadata endpoint for CHaRM frontend."""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN


@websocket_api.websocket_command({"type": "charm/rooms"})
@callback
def ws_rooms(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """List configured rooms dynamically; each config entry contributes one."""
    rooms = hass.data.get(DOMAIN, {}).get("rooms", {})
    connection.send_result(
        msg["id"],
        {"rooms": [
            room.as_dict()
            for room in sorted(rooms.values(), key=lambda r: r.name.lower())
        ]},
    )
