"""Household Alexa scene publisher, safely disabled by default.

Alexa does not provide the originating Echo to a Home Assistant scene.
Scenes are observe-only by default. An explicitly live-enabled room opts
into CHaRM's own serial Echo attribution/router; existing Alexa TV scripts,
Routines, entity IDs, and cloud exposure remain unchanged.
"""

from __future__ import annotations

import asyncio
import logging
import time
from typing import Any

from homeassistant.components.scene import Scene
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .alexa_catalog import (VoiceIntent, snapshot_intents, serialize_intents,
    deserialize_intents, add_voice_channel, add_household_voice_channels, append_missing_controls)
from .const import (
    CONF_ALEXA_LIVE_ENABLED, CONF_ALEXA_SCENES, CONF_HOUSEHOLD_FAVORITES, DOMAIN
)
from .household import is_household_entry, effective_favorites
from homeassistant.helpers.storage import Store
from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify
from .favorites import parse_favorites
from .alexa_voice import AlexaVoiceRouter

_LOGGER = logging.getLogger(__name__)
OBSERVED_EVENT = "charm_alexa_intent_observed"


class CharmAlexaScene(Scene):
    """Stateless, one-shot scene that records a voice intent without TV action."""

    _attr_should_poll = False

    def __init__(self, intent: VoiceIntent) -> None:
        self.intent = intent
        # No room ID in the unique ID: one scene per household favorite.
        self._attr_unique_id = f"charm_voice_{intent.key}"
        self._attr_name = intent.name
        self._attr_icon = (
            "mdi:television-play" if intent.kind == "favorite"
            else "mdi:voice"
        )

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {
            "charm_voice_phase": (
                "direct_live" if self.hass is not None and (self.hass.data[DOMAIN].get("household") or {}).get("alexa_routing_mode") == "direct" else "pilot_live" if self.hass is not None and any(
                    room.config.get(CONF_ALEXA_LIVE_ENABLED, False)
                    for room in self.hass.data[DOMAIN]["rooms"].values()
                ) else "observe_only"
            ),
            "charm_intent": self.intent.action,
            "charm_kind": self.intent.kind,
            "charm_room_channels": dict(self.intent.room_channels),
        }

    def update_intent(self, intent: VoiceIntent) -> None:
        self.intent = intent
        self._attr_name = intent.name
        if self.hass is not None:
            self.async_write_ha_state()

    async def async_activate(self, **kwargs: Any) -> None:
        """One Alexa activation creates one attribution request, never a fixed-room tune.

        With no live-enabled rooms this remains the original safe diagnostic
        scene. When a room opts in, the serialized router takes ownership of
        attribution in the background and reports result events.
        """
        intent = self.intent
        rooms = self.hass.data[DOMAIN]["rooms"]
        household = self.hass.data[DOMAIN].get("household") or {}
        direct = household.get("alexa_routing_mode") == "direct" and household.get("alexa_scenes", False)
        enabled = direct or any(
            room.config.get("alexa_live_enabled", False)
            for room in rooms.values()
        )
        self.hass.bus.async_fire(
            OBSERVED_EVENT,
            {
                "key": intent.key,
                "name": intent.name,
                "kind": intent.kind,
                "action": intent.action,
                "room_channels": dict(intent.room_channels),
                "routing": "direct" if direct else ("queued_for_attribution" if enabled else "observe_only"),
            },
        )
        if not enabled:
            _LOGGER.info(
                "CHaRM Alexa observe-only scene activated: %s (no TV action)",
                intent.name,
            )
            return
        router = self.hass.data[DOMAIN].get("alexa_voice_router")
        if router is None:
            _LOGGER.error("CHaRM Alexa voice router not initialized; ignored %s", intent.name)
            return
        # HA scene activation returns without waiting for Echo correlation
        # or any cold-start tuning/HDMI delays.
        self.hass.async_create_task(
            router.async_route(intent, time.time()),
            f"CHaRM Alexa: {intent.key}",
        )


class AlexaSceneManager:
    """Single household publisher; keep catalog in sync as rooms change."""

    def __init__(
        self,
        hass: HomeAssistant,
        entry_id: str,
        add_entities: AddEntitiesCallback,
    ) -> None:
        self.hass = hass
        self.entry_id = entry_id
        self._add_entities = add_entities
        self._entities: dict[str, CharmAlexaScene] = {}
        self._lock = asyncio.Lock()
        self._store = Store(hass, 1, "charm_voice_catalog")
        self._intents = None
        self.migration_missing = []

    async def _async_load_catalog(self) -> None:
        if self._intents is not None:
            return
        saved = await self._store.async_load()
        if saved is not None:
            self._intents = deserialize_intents(saved["intents"])
            self.migration_missing = saved.get("migration_missing", [])
            updated = append_missing_controls(self._intents, self.migration_missing)
            if updated != self._intents:
                await self._store.async_save({"intents": serialize_intents(updated), "migration_missing": self.migration_missing})
                self._intents = updated
            return
        data = self.hass.data[DOMAIN]
        entries = self.hass.config_entries.async_entries(DOMAIN)
        intents, conflicts = snapshot_intents(
            data["rooms"], data.get("household"), entries, slugify, effective_favorites
        )
        # Preserve existing registry names and unique IDs across the upgrade.
        from dataclasses import replace
        registry = er.async_get(self.hass)
        previous = {entity.unique_id: entity for entity in registry.entities.values()
                    if entity.platform == DOMAIN and entity.entity_id.startswith("scene.")}
        intents = [replace(intent, name=previous["charm_voice_" + intent.key].original_name)
                   if "charm_voice_" + intent.key in previous
                   and previous["charm_voice_" + intent.key].original_name
                   else intent for intent in intents]
        # Do not silently discard a registered scene that cannot be reconstructed.
        missing = set(previous) - {"charm_voice_" + intent.key for intent in intents}
        missing = {key for key in missing if key.startswith("charm_voice_")}
        if missing:
            _LOGGER.warning("CHaRM: registry contains %s historical scenes not present in the current legacy favorites; registry entries are untouched", len(missing))
        for name in conflicts:
            _LOGGER.warning("CHaRM: ambiguous legacy voice favorite %r", name)
        self.migration_missing = sorted(missing)
        await self._store.async_save({"intents": serialize_intents(intents), "migration_missing": self.migration_missing})
        self._intents = intents

    @property
    def intents(self):
        return tuple(self._intents or ())

    async def async_refresh(self) -> None:
        """Publish the independent, persistent catalog; never infer deletions."""
        async with self._lock:
            await self._async_load_catalog()
            self._publish()

    def _publish(self):
        new = []
        for intent in self._intents:
            if intent.key not in self._entities:
                entity = CharmAlexaScene(intent)
                self._entities[intent.key] = entity
                new.append(entity)
        if new:
            self._add_entities(new)

    async def async_add_channel(self, label, number):
        async with self._lock:
            await self._async_load_catalog()
            rooms = self.hass.data[DOMAIN]["rooms"]
            if not rooms:
                raise ValueError("Configure a television first.")
            updated = add_voice_channel(self._intents, label, number, rooms)
            await self._store.async_save({"intents": serialize_intents(updated), "migration_missing": self.migration_missing})
            self._intents = updated
            self._publish()

    async def async_add_household_favorites(self, favorites):
        async with self._lock:
            await self._async_load_catalog()
            rooms = self.hass.data[DOMAIN]["rooms"]
            updated = add_household_voice_channels(
                self._intents, favorites, rooms, self.migration_missing
            )
            if updated != self._intents:
                await self._store.async_save({"intents": serialize_intents(updated), "migration_missing": self.migration_missing})
                self._intents = updated
                self._publish()

    async def async_delete_channel(self, key):
        async with self._lock:
            await self._async_load_catalog()
            if not any(i.key == key and i.kind == "favorite" for i in self._intents):
                raise ValueError("Only existing channel voice scenes can be removed.")
            updated = [i for i in self._intents if i.key != key]
            await self._store.async_save({"intents": serialize_intents(updated), "migration_missing": self.migration_missing})
            self._intents = updated
            entity = self._entities.pop(key, None)
            if entity is not None:
                await entity.async_remove()

    async def async_remove_all(self) -> None:
        """Retire legacy room-owned scenes before household takes ownership."""
        async with self._lock:
            for entity in list(self._entities.values()):
                if entity.hass is not None:
                    await entity.async_remove()
            self._entities.clear()


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Household owns Alexa scenes when configured, legacy room otherwise."""
    data = hass.data[DOMAIN]
    household = data.get("household")
    is_household = is_household_entry(entry)
    if not is_household and (household is not None or any(
        is_household_entry(item) for item in hass.config_entries.async_entries(DOMAIN)
    )):
        # A household entry owns publishing even if the old room still has
        # its legacy publisher option. No duplicate scene platforms.
        return
    enabled = entry.options.get(
        CONF_ALEXA_SCENES, entry.data.get(CONF_ALEXA_SCENES, False)
    )
    if not enabled:
        return

    manager = data.get("alexa_scene_manager")
    if manager is not None:
        if manager.entry_id != entry.entry_id:
            _LOGGER.error(
                "More than one CHaRM room requested Alexa scene publishing; "
                "ignoring entry %s to avoid duplicate scenes",
                entry.entry_id,
            )
        return

    if "alexa_voice_router" not in data:
        router = AlexaVoiceRouter(hass)
        await router.async_load()
        data["alexa_voice_router"] = router

    manager = AlexaSceneManager(hass, entry.entry_id, async_add_entities)
    data["alexa_scene_manager"] = manager
    await manager.async_refresh()
