"""Household Alexa scene publisher, safely disabled by default.

Alexa does not provide the originating Echo to a Home Assistant scene.
These scenes are OBSERVE-ONLY in Phase 1. They never call a TV or the
existing production Alexa room router; that adapter needs a later tested
opt-in change to the source-room router.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.components.scene import Scene
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .alexa_catalog import VoiceIntent, build_voice_catalog
from .const import CONF_ALEXA_SCENES, DOMAIN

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
            "charm_voice_phase": "observe_only",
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
        """Publish a diagnostic event only; never control any device."""
        intent = self.intent
        self.hass.bus.async_fire(
            OBSERVED_EVENT,
            {
                "key": intent.key,
                "name": intent.name,
                "kind": intent.kind,
                "action": intent.action,
                # Hints only. The future Echo router must confirm the
                # correct source room before selecting one of these numbers.
                "room_channels": dict(intent.room_channels),
                "routing": "observe_only",
            },
        )
        _LOGGER.info(
            "CHaRM Alexa observe-only scene activated: %s (no TV action)",
            intent.name,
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

    async def async_refresh(self) -> None:
        """Reconcile global favorites without creating duplicate scenes."""
        async with self._lock:
            rooms = self.hass.data[DOMAIN]["rooms"]
            intents, conflicts = build_voice_catalog(rooms)
            for name in conflicts:
                _LOGGER.warning(
                    "CHaRM Alexa scenes: ambiguous favorite %r within one "
                    "room; no scene was created for that name",
                    name,
                )
            desired = {intent.key: intent for intent in intents}
            for key in set(self._entities) - set(desired):
                entity = self._entities.pop(key)
                await entity.async_remove()

            new: list[CharmAlexaScene] = []
            for key, intent in desired.items():
                if key in self._entities:
                    if self._entities[key].intent != intent:
                        self._entities[key].update_intent(intent)
                    continue
                entity = CharmAlexaScene(intent)
                self._entities[key] = entity
                new.append(entity)
            if new:
                self._add_entities(new)


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """One opted-in room publishes scenes for ALL CHaRM rooms."""
    enabled = entry.options.get(
        CONF_ALEXA_SCENES, entry.data.get(CONF_ALEXA_SCENES, False)
    )
    if not enabled:
        return

    data = hass.data[DOMAIN]
    manager = data.get("alexa_scene_manager")
    if manager is not None:
        if manager.entry_id != entry.entry_id:
            _LOGGER.error(
                "More than one CHaRM room requested Alexa scene publishing; "
                "ignoring entry %s to avoid duplicate scenes",
                entry.entry_id,
            )
        return

    manager = AlexaSceneManager(hass, entry.entry_id, async_add_entities)
    data["alexa_scene_manager"] = manager
    await manager.async_refresh()
