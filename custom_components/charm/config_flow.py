"""UI configuration for one CHaRM room per config entry."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector
from homeassistant.util import slugify

from .const import (
    CONF_AUDIO_ENTITY,
    CONF_NAME,
    CONF_POWER_MODE,
    CONF_STREAMER_MEDIA,
    CONF_STREAMER_REMOTE,
    CONF_STREAMER_TYPE,
    CONF_TV_ENTITY,
    CONF_UNAVAILABLE_IS_OFF,
    DOMAIN,
    POWER_HYBRID,
    POWER_MODES,
    POWER_OBSERVED,
    STREAMER_APPLE,
    STREAMER_TYPES,
)


def _entity(domain: str | list[str]) -> selector.EntitySelector:
    return selector.EntitySelector(
        selector.EntitySelectorConfig(domain=domain)
    )


def _schema(defaults: dict[str, Any] | None = None, *, show_name: bool = True) -> vol.Schema:
    defaults = defaults or {}
    fields: dict[Any, Any] = {}
    if show_name:
        fields[vol.Required(CONF_NAME, default=defaults.get(CONF_NAME, ""))] = str
    fields[
        vol.Required(
            CONF_STREAMER_TYPE,
            default=defaults.get(CONF_STREAMER_TYPE, STREAMER_APPLE),
        )
    ] = vol.In(STREAMER_TYPES)
    fields[vol.Required(CONF_STREAMER_MEDIA)] = _entity("media_player")
    fields[vol.Required(CONF_STREAMER_REMOTE)] = _entity("remote")
    fields[vol.Optional(CONF_TV_ENTITY)] = _entity(["media_player", "remote"])
    fields[vol.Optional(CONF_AUDIO_ENTITY)] = _entity("media_player")
    fields[
        vol.Required(
            CONF_POWER_MODE,
            default=defaults.get(CONF_POWER_MODE, POWER_HYBRID),
        )
    ] = vol.In(POWER_MODES)
    fields[
        vol.Required(
            CONF_UNAVAILABLE_IS_OFF,
            default=defaults.get(CONF_UNAVAILABLE_IS_OFF, False),
        )
    ] = bool
    # Selectors preserve previous values as suggested values rather than
    # imposing defaults on optional entity selectors.
    for key in (
        CONF_STREAMER_MEDIA,
        CONF_STREAMER_REMOTE,
        CONF_TV_ENTITY,
        CONF_AUDIO_ENTITY,
    ):
        if defaults.get(key):
            for marker in list(fields):
                if marker.schema == key:
                    value = fields.pop(marker)
                    description = {"suggested_value": defaults[key]}
                    wrapper = (
                        vol.Required(key, description=description)
                        if key in (CONF_STREAMER_MEDIA, CONF_STREAMER_REMOTE)
                        else vol.Optional(key, description=description)
                    )
                    fields[wrapper] = value
                    break
    return vol.Schema(fields)


def _valid(data: dict[str, Any]) -> bool:
    """Known/observed power requires a TV state entity."""
    return data.get(CONF_POWER_MODE) != POWER_OBSERVED or bool(
        data.get(CONF_TV_ENTITY)
    )


class CharmConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create one CHaRM config entry per room."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            room_id = slugify(user_input[CONF_NAME])
            if not room_id:
                errors["base"] = "invalid_room"
            elif not _valid(user_input):
                errors["base"] = "tv_required"
            elif any(
                slugify(entry.data.get(CONF_NAME, "")) == room_id
                or entry.data.get(CONF_STREAMER_MEDIA) == user_input[CONF_STREAMER_MEDIA]
                for entry in self._async_current_entries()
            ):
                errors["base"] = "already_configured"
            else:
                return self.async_create_entry(
                    title=user_input[CONF_NAME], data=user_input
                )
        return self.async_show_form(
            step_id="user",
            data_schema=_schema(user_input),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        """Return the editing flow."""
        return CharmOptionsFlow()


class CharmOptionsFlow(config_entries.OptionsFlowWithReload):
    """Allow changing room devices and policy without recreating it."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        current = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            merged = {**current, **user_input}
            if not _valid(merged):
                return self.async_show_form(
                    step_id="init",
                    data_schema=_schema(merged, show_name=False),
                    errors={"base": "tv_required"},
                )
            # Explicitly clear previously selected optional entities.
            for key in (CONF_TV_ENTITY, CONF_AUDIO_ENTITY):
                merged[key] = user_input.get(key, "")
            merged.pop(CONF_NAME, None)
            return self.async_create_entry(data=merged)
        return self.async_show_form(
            step_id="init",
            data_schema=_schema(current, show_name=False),
        )
