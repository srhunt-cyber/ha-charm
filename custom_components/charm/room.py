"""A CHaRM room coordinates existing HA entities; no direct TV networking."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError

from .const import (
    CONF_AUDIO_ENTITY,
    CONF_NAME,
    CONF_POWER_MODE,
    CONF_STREAMER_MEDIA,
    CONF_STREAMER_REMOTE,
    CONF_STREAMER_TYPE,
    CONF_TV_ENTITY,
    CONF_UNAVAILABLE_IS_OFF,
    POWER_HYBRID,
    STREAMER_APPLE,
)
from .keymaps import translate
from .power import observed_power, resolved_power


class CharmRoom:
    """One configured TV room."""

    def __init__(
        self, hass: HomeAssistant, room_id: str, config: Mapping[str, Any]
    ) -> None:
        self.hass = hass
        self.room_id = room_id
        self.config = dict(config)
        self.inferred_on: bool | None = None
        self._listeners: list[Callable[[], None]] = []

    @property
    def name(self) -> str:
        return str(self.config[CONF_NAME])

    @property
    def streamer_type(self) -> str:
        return str(self.config[CONF_STREAMER_TYPE])

    @property
    def tv_entity(self) -> str | None:
        return self.config.get(CONF_TV_ENTITY) or None

    def add_listener(self, listener: Callable[[], None]) -> Callable[[], None]:
        """Subscribe to inferred state changes; return unsubscriber."""
        self._listeners.append(listener)

        def unsubscribe() -> None:
            if listener in self._listeners:
                self._listeners.remove(listener)

        return unsubscribe

    def _notify(self) -> None:
        for listener in tuple(self._listeners):
            listener()

    @property
    def is_on(self) -> bool | None:
        tv_state = (
            self.hass.states.get(self.tv_entity)
            if self.tv_entity
            else None
        )
        observed = observed_power(
            tv_state.state if tv_state is not None else None,
            unavailable_is_off=bool(
                self.config.get(CONF_UNAVAILABLE_IS_OFF, False)
            ),
        )
        return resolved_power(
            self.config.get(CONF_POWER_MODE, POWER_HYBRID),
            observed,
            self.inferred_on,
        )

    async def _call(self, domain: str, service: str, entity: str, **data: Any) -> None:
        if not self.hass.services.has_service(domain, service):
            raise HomeAssistantError(f"Missing HA action {domain}.{service}")
        await self.hass.services.async_call(
            domain, service, {"entity_id": entity, **data}, blocking=True
        )

    async def async_power_on(self) -> None:
        """Wake TV if exposed, then wake streamer (CEC otherwise)."""
        if self.tv_entity:
            await self._call(self.tv_entity.split(".")[0], "turn_on", self.tv_entity)
        await self._call(
            "remote", "turn_on", self.config[CONF_STREAMER_REMOTE]
        )
        await self._call(
            "media_player", "turn_on", self.config[CONF_STREAMER_MEDIA]
        )
        self.inferred_on = True
        self._notify()

    async def async_power_off(self) -> None:
        """Suspend streamer and power off TV if HA exposes it."""
        remote = self.config[CONF_STREAMER_REMOTE]
        if self.streamer_type == STREAMER_APPLE:
            # HA Apple TV integration supports the 'suspend' command.
            await self._call("remote", "send_command", remote, command="suspend")
        else:
            await self._call("remote", "turn_off", remote)
        if self.tv_entity:
            await self._call(self.tv_entity.split(".")[0], "turn_off", self.tv_entity)
        self.inferred_on = False
        self._notify()

    async def async_send_key(self, key: str) -> None:
        """Route a canonical key through the selected streamer driver."""
        translated = translate(self.streamer_type, key)
        await self._call(
            "remote", "send_command", self.config[CONF_STREAMER_REMOTE],
            command=translated,
        )

    async def async_volume(self, operation: str) -> None:
        """Prefer a dedicated volume device, then TV, then streamer."""
        entity = (
            self.config.get(CONF_AUDIO_ENTITY)
            or self.tv_entity
            or self.config[CONF_STREAMER_MEDIA]
        )
        if entity.split(".")[0] != "media_player":
            raise HomeAssistantError(
                "Volume requires a media_player audio or TV entity"
            )
        if operation == "mute":
            state = self.hass.states.get(entity)
            currently_muted = (
                bool(state.attributes.get("is_volume_muted", False))
                if state else False
            )
            await self._call(
                "media_player", "volume_mute", entity,
                is_volume_muted=not currently_muted,
            )
        elif operation in ("volume_up", "volume_down"):
            await self._call("media_player", operation, entity)
        else:
            raise ValueError(f"Unsupported volume operation: {operation}")
