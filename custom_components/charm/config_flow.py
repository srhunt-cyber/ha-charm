"""Create as many CHaRM rooms as desired through Home Assistant's UI."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import entity_registry as er, selector
from homeassistant.util import slugify

from .const import (
    CONF_AUDIO_ENTITY,
    CONF_ANDROID_ADB_MEDIA,
    CONF_ADB_NAVIGATION,
    CONF_ALEXA_SCENES,
    CONF_ALEXA_ECHO_EVENTS,
    CONF_ALEXA_LIVE_ENABLED,
    CONF_APPLE_POST_TUNE_GUARD_SECONDS,
    CONF_CHANNELS_APP,
    CONF_CHANNELS_IP,
    CONF_CHANNELS_SCHEME,
    CHANNELS_SCHEMES,
    CONF_DEFAULT_CHANNEL,
    CONF_FAVORITES,
    CONF_HDMI_SETTLE_SECONDS,
    CONF_NAME,
    CONF_POWER_MODE,
    CONF_REMOTE_PROFILE,
    REMOTE_PROFILES,
    STREAMER_INTEGRATED,
    STREAMER_ANDROID,
    REMOTE_BRAVIA,
    REMOTE_ANDROID,
    CONF_STREAMER_MEDIA,
    CONF_STREAMER_REMOTE,
    CONF_STREAMER_TYPE,
    CONF_TV_ENTITY,
    CONF_TV_SOURCE,
    CONF_UNAVAILABLE_IS_OFF,
    CONF_TV_WAKE_VIA_STREAMER_CEC,
    DOMAIN,
    POWER_HYBRID,
    POWER_MODES,
    POWER_OBSERVED,
    STREAMER_APPLE,
    STREAMER_TYPES,
)
from .favorites import (household_favorite_superset, normalize_channel,
                        normalize_client_ip, parse_favorites)
from .alexa_echo_mapping import validate_echo_assignments


def _schema(
    defaults: dict[str, Any] | None = None, *, show_name: bool = True
) -> vol.Schema:
    values = defaults or {}
    fields: dict[Any, Any] = {}

    def required(key: str, validator: Any, default: Any = None) -> None:
        desc = (
            {"suggested_value": values[key]}
            if key in values
            else ({"suggested_value": default} if default is not None else {})
        )
        fields[vol.Required(key, description=desc)] = validator

    def optional(key: str, validator: Any) -> None:
        desc = {"suggested_value": values[key]} if key in values else {}
        fields[vol.Optional(key, description=desc)] = validator

    if show_name:
        required(CONF_NAME, selector.TextSelector(), "Living Room")
    required(
        CONF_STREAMER_TYPE,
        selector.SelectSelector(selector.SelectSelectorConfig(
            options=[
                {"value": STREAMER_APPLE, "label": "Apple TV + television"},
                {"value": STREAMER_ANDROID, "label": "Android / Google TV streaming box"},
                {"value": STREAMER_INTEGRATED, "label": "Smart TV with built-in Android / Google TV"},
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )),
        STREAMER_APPLE,
    )
    required(
        CONF_REMOTE_PROFILE,
        selector.SelectSelector(selector.SelectSelectorConfig(
            options=[
                {"value": REMOTE_ANDROID, "label": "Standard keys (Apple TV or Android TV Remote)"},
                {"value": REMOTE_BRAVIA, "label": "Sony Bravia direct keys (built-in TV only)"},
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )),
        REMOTE_ANDROID,
    )
    required(CONF_STREAMER_MEDIA, selector.EntitySelector(
        selector.EntitySelectorConfig(domain="media_player")
    ))
    required(CONF_STREAMER_REMOTE, selector.EntitySelector(
        selector.EntitySelectorConfig(domain="remote")
    ))
    optional(CONF_TV_ENTITY, selector.EntitySelector(
        selector.EntitySelectorConfig(domain=["media_player", "remote"])
    ))
    optional(CONF_AUDIO_ENTITY, selector.EntitySelector(
        selector.EntitySelectorConfig(domain="media_player")
    ))
    optional(CONF_ANDROID_ADB_MEDIA, selector.EntitySelector(
        selector.EntitySelectorConfig(domain=["remote", "media_player"])
    ))
    required(CONF_ADB_NAVIGATION, bool, False)
    required(CONF_ALEXA_SCENES, bool, False)
    required(CONF_ALEXA_LIVE_ENABLED, bool, False)
    # Select actual Alexa Devices VOICE EVENT entities, not the Echo media
    # player; multiple source Echos may intentionally target one TV.
    optional(CONF_ALEXA_ECHO_EVENTS, selector.EntitySelector(
        selector.EntitySelectorConfig(
            domain="event", integration="alexa_devices", multiple=True,
        )
    ))
    required(
        CONF_POWER_MODE,
        selector.SelectSelector(selector.SelectSelectorConfig(
            options=[
                {"value": POWER_HYBRID, "label": "Hybrid (recommended: TV state + recent commands)"},
                {"value": POWER_OBSERVED, "label": "Observed (trust the TV entity state only)"},
                {"value": "inferred", "label": "Inferred (track commands, no TV status)"},
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )),
        POWER_HYBRID,
    )
    required(CONF_UNAVAILABLE_IS_OFF, bool, False)
    required(CONF_TV_WAKE_VIA_STREAMER_CEC, bool, False)
    required(
        CONF_HDMI_SETTLE_SECONDS,
        selector.NumberSelector(selector.NumberSelectorConfig(
            min=0, max=20, step=1, mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement="s",
        )),
        0,
    )
    required(
        CONF_APPLE_POST_TUNE_GUARD_SECONDS,
        selector.NumberSelector(selector.NumberSelectorConfig(
            min=0, max=30, step=1, mode=selector.NumberSelectorMode.BOX,
            unit_of_measurement="s",
        )),
        0,
    )
    optional(CONF_TV_SOURCE, selector.TextSelector())
    optional(CONF_CHANNELS_IP, selector.TextSelector())
    optional(CONF_CHANNELS_APP, selector.TextSelector())
    required(
        CONF_CHANNELS_SCHEME,
        selector.SelectSelector(selector.SelectSelectorConfig(
            options=[
                {"value": "channels", "label": "Channels (Apple TV App Store)"},
                {"value": "channels-beta", "label": "Channels Beta (Apple TV TestFlight)"},
            ],
            mode=selector.SelectSelectorMode.DROPDOWN,
        )),
        "channels",
    )
    optional(CONF_DEFAULT_CHANNEL, selector.TextSelector())
    optional(CONF_FAVORITES, selector.TextSelector(
        selector.TextSelectorConfig(multiline=True)
    ))
    return vol.Schema(fields)



def _inherited_favorites(entries: list[Any]) -> str:
    """Snapshot configured room favorites, with latest entry options winning."""
    return household_favorite_superset(
        str(({**entry.data, **entry.options}.get(CONF_FAVORITES) or ""))
        for entry in entries
    )

def _validate(data: dict[str, Any]) -> dict[str, str]:
    """Validation is per room and does not require other rooms online."""
    if data.get(CONF_ALEXA_LIVE_ENABLED) and not data.get(CONF_ALEXA_ECHO_EVENTS):
        return {"base": "alexa_live_needs_echo"}
    try:
        mode = data.get(CONF_STREAMER_TYPE)
        remote_type = data.get(CONF_REMOTE_PROFILE, REMOTE_ANDROID)
        if mode == STREAMER_APPLE and remote_type != REMOTE_ANDROID:
            return {"base": "invalid_remote"}
        if mode == STREAMER_ANDROID and remote_type != REMOTE_ANDROID:
            return {"base": "invalid_remote"}
        if data.get(CONF_TV_WAKE_VIA_STREAMER_CEC) and (
            mode != STREAMER_ANDROID or not data.get(CONF_TV_ENTITY)
        ):
            return {"base": "cec_wake_needs_external_tv"}
        if (
            data.get(CONF_POWER_MODE) == POWER_OBSERVED
            and not (data.get(CONF_TV_ENTITY) or mode == STREAMER_INTEGRATED)
        ):
            return {"base": "tv_required"}
        # An integrated TV is the video source: never switch the TV to HDMI.
        if mode == STREAMER_INTEGRATED and data.get(CONF_TV_SOURCE):
            return {"base": "integrated_hdmi"}
        if mode == STREAMER_APPLE and data.get(CONF_ANDROID_ADB_MEDIA):
            return {"base": "adb_android_only"}
        if data.get(CONF_ADB_NAVIGATION) and (
            mode == STREAMER_APPLE or not data.get(CONF_ANDROID_ADB_MEDIA)
        ):
            return {"base": "adb_navigation_needs_launcher"}
        if data.get(CONF_CHANNELS_IP):
            normalize_client_ip(data[CONF_CHANNELS_IP])
        if data.get(CONF_DEFAULT_CHANNEL):
            normalize_channel(data[CONF_DEFAULT_CHANNEL])
        parse_favorites(data.get(CONF_FAVORITES, ""))
    except (ValueError, TypeError):
        return {"base": "invalid_channels"}
    return {}


def _validate_alexa_room_assignments(
    hass: Any,
    candidate: dict[str, Any],
    other_entries: list[Any],
) -> dict[str, str]:
    """Reject unregistered/wrong-integration voice events and shared Echos.

    The integration's multiple-entity selector keeps normal user input
    constrained to Alexa Devices, and the HA registry provides an independent
    server-side check. No Alexa action is dispatched by this configuration.
    """
    selected = candidate.get(CONF_ALEXA_ECHO_EVENTS, [])
    registry = er.async_get(hass)
    platforms = {
        entity_id: (
            entry.platform if (entry := registry.async_get(entity_id)) else None
        )
        for entity_id in selected
        if isinstance(entity_id, str)
    } if isinstance(selected, (list, tuple)) else {}
    other_assignments = [
        {**entry.data, **entry.options}.get(CONF_ALEXA_ECHO_EVENTS, [])
        for entry in other_entries
    ]
    error = validate_echo_assignments(
        selected, other_assignments, platforms
    )
    return {"base": error} if error is not None else {}


class CharmConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Add an arbitrary number of rooms; unique room and streamer per entry."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            name = user_input[CONF_NAME].strip()
            room_id = slugify(name)
            if not room_id:
                errors = {"base": "invalid_room"}
            else:
                errors = _validate(user_input)
            if not errors and any(
                slugify(entry.data.get(CONF_NAME, "")) == room_id
                or entry.data.get(CONF_STREAMER_MEDIA) == user_input[CONF_STREAMER_MEDIA]
                for entry in self._async_current_entries()
            ):
                errors = {"base": "already_configured"}
            if not errors and user_input.get(CONF_ALEXA_SCENES, False) and any(
                {**entry.data, **entry.options}.get(CONF_ALEXA_SCENES, False)
                for entry in self._async_current_entries()
            ):
                errors = {"base": "alexa_publisher_exists"}
            if not errors:
                errors = _validate_alexa_room_assignments(
                    self.hass, user_input, self._async_current_entries()
                )
            if not errors:
                user_input[CONF_NAME] = name
                await self.async_set_unique_id(room_id)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title=name, data=user_input)
        # The first time a new room opens, show the safe household union
        # as EDITABLE defaults. Never override a user's submitted list when
        # this form is re-rendered after a validation error.
        defaults = user_input
        if defaults is None:
            inherited = _inherited_favorites(self._async_current_entries())
            defaults = {CONF_FAVORITES: inherited} if inherited else None
        return self.async_show_form(
            step_id="user", data_schema=_schema(defaults), errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> config_entries.OptionsFlow:
        return CharmOptionsFlow()


class CharmOptionsFlow(config_entries.OptionsFlowWithReload):
    """Edit an existing room without modifying any other room."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        existing = {**self.config_entry.data, **self.config_entry.options}
        if user_input is not None:
            merged = {**existing, **user_input}
            for key in (
                CONF_TV_ENTITY, CONF_AUDIO_ENTITY, CONF_ANDROID_ADB_MEDIA, CONF_TV_SOURCE,
                CONF_CHANNELS_IP, CONF_CHANNELS_APP, CONF_DEFAULT_CHANNEL,
                CONF_FAVORITES,
            ):
                merged[key] = user_input.get(key, "")
            # Multiple-entity selectors can omit the key when cleared.
            # Don't keep a stale Office -> Bar assignment after removing it.
            merged[CONF_ALEXA_ECHO_EVENTS] = user_input.get(
                CONF_ALEXA_ECHO_EVENTS, []
            )
            errors = _validate(merged)
            # An edit must not let two independently configured rooms point
            # at the same streaming media player.
            if not errors:
                for other in self.hass.config_entries.async_entries(DOMAIN):
                    if other.entry_id == self.config_entry.entry_id:
                        continue
                    bound = other.options.get(
                        CONF_STREAMER_MEDIA, other.data.get(CONF_STREAMER_MEDIA)
                    )
                    if bound == merged[CONF_STREAMER_MEDIA]:
                        errors = {"base": "already_configured"}
                        break
                    if merged.get(CONF_ALEXA_SCENES, False) and {
                        **other.data, **other.options
                    }.get(CONF_ALEXA_SCENES, False):
                        errors = {"base": "alexa_publisher_exists"}
                        break
            if not errors:
                others = [
                    entry for entry in self.hass.config_entries.async_entries(DOMAIN)
                    if entry.entry_id != self.config_entry.entry_id
                ]
                errors = _validate_alexa_room_assignments(
                    self.hass, merged, others
                )
            if errors:
                return self.async_show_form(
                    step_id="init", data_schema=_schema(merged, show_name=False),
                    errors=errors,
                )
            merged.pop(CONF_NAME, None)
            # OptionsFlowWithReload reloads this entry only after saving.
            return self.async_create_entry(data=merged)
        # A room configured before this feature may have no favorites.
        # Seed its first Configure form from OTHER rooms, but respect an
        # explicitly saved empty list (user chose to clear presets).
        defaults = dict(existing)
        if (not defaults.get(CONF_FAVORITES)
                and CONF_FAVORITES not in self.config_entry.options):
            inherited = _inherited_favorites([
                entry for entry in self.hass.config_entries.async_entries(DOMAIN)
                if entry.entry_id != self.config_entry.entry_id
            ])
            if inherited:
                defaults[CONF_FAVORITES] = inherited
        return self.async_show_form(
            step_id="init", data_schema=_schema(defaults, show_name=False),
        )
