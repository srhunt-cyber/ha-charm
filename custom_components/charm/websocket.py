"""Read-only multiroom metadata endpoint for CHaRM frontend."""

from __future__ import annotations

from typing import Any

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, CONF_ROOM_ORDER
from .household import ordered_rooms, public_household_settings


@websocket_api.websocket_command({"type": "charm/rooms"})
@callback
def ws_rooms(
    hass: HomeAssistant,
    connection: websocket_api.ActiveConnection,
    msg: dict[str, Any],
) -> None:
    """List configured rooms dynamically; each config entry contributes one."""
    data = hass.data.get(DOMAIN, {})
    rooms = data.get("rooms", {})
    household = data.get("household") or {}
    connection.send_result(
        msg["id"],
        {
            "rooms": [
                room.as_dict()
                for room in ordered_rooms(rooms, household.get(CONF_ROOM_ORDER, ""))
            ],
            "household": public_household_settings(household),
        },
    )
