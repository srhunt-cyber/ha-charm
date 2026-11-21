"""CHaRM: portable room-based TV remote integration."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.util import slugify

from .const import (
    ATTR_KEY,
    ATTR_ROOM,
    CONF_NAME,
    DOMAIN,
    PLATFORMS,
    SERVICE_MUTE,
    SERVICE_POWER_OFF,
    SERVICE_POWER_ON,
    SERVICE_SEND_KEY,
    SERVICE_VOLUME_DOWN,
    SERVICE_VOLUME_UP,
)
from .keymaps import KEYS
from .room import CharmRoom

SERVICE_ROOM_SCHEMA = vol.Schema({vol.Required(ATTR_ROOM): cv.string})
SERVICE_KEY_SCHEMA = vol.Schema(
    {
        vol.Required(ATTR_ROOM): cv.string,
        vol.Required(ATTR_KEY): vol.In(KEYS),
    }
)


def _room_id(entry: ConfigEntry) -> str:
    """Stable ID derived from the originally configured room name."""
    return slugify(str(entry.data[CONF_NAME]))


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Register CHaRM actions regardless of configured room count."""
    hass.data.setdefault(DOMAIN, {})

    async def get_room(call: ServiceCall) -> CharmRoom:
        room_id = slugify(call.data[ATTR_ROOM])
        room = hass.data[DOMAIN].get(room_id)
        if room is None:
            raise HomeAssistantError(f"CHaRM room {room_id!r} is not configured")
        return room

    async def handle_power_on(call: ServiceCall) -> None:
        await (await get_room(call)).async_power_on()

    async def handle_power_off(call: ServiceCall) -> None:
        await (await get_room(call)).async_power_off()

    async def handle_key(call: ServiceCall) -> None:
        await (await get_room(call)).async_send_key(call.data[ATTR_KEY])

    async def handle_volume(call: ServiceCall, operation: str) -> None:
        await (await get_room(call)).async_volume(operation)

    hass.services.async_register(
        DOMAIN, SERVICE_POWER_ON, handle_power_on, schema=SERVICE_ROOM_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_POWER_OFF, handle_power_off, schema=SERVICE_ROOM_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SEND_KEY, handle_key, schema=SERVICE_KEY_SCHEMA
    )
    for operation in (SERVICE_VOLUME_UP, SERVICE_VOLUME_DOWN, SERVICE_MUTE):
        async def volume_handler(call: ServiceCall, op: str = operation) -> None:
            await handle_volume(call, op)

        hass.services.async_register(
            DOMAIN, operation, volume_handler, schema=SERVICE_ROOM_SCHEMA
        )
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Load one room config entry and its remote entity."""
    room_id = _room_id(entry)
    existing = hass.data.setdefault(DOMAIN, {}).get(room_id)
    if existing is not None:
        raise HomeAssistantError(f"Duplicate CHaRM room ID: {room_id}")
    settings = {**entry.data, **entry.options}
    hass.data[DOMAIN][room_id] = CharmRoom(hass, room_id, settings)
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except Exception:
        hass.data[DOMAIN].pop(room_id, None)
        raise
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Remove a room and its entity safely."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data[DOMAIN].pop(_room_id(entry), None)
    return unloaded
