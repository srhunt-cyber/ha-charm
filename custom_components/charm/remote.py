"""One virtual remote entity per CHaRM room."""

from __future__ import annotations

from collections.abc import Iterable

from homeassistant.components.remote import RemoteEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import Event, HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import slugify

from .const import CONF_NAME, CONF_STREAMER_MEDIA, CONF_STREAMER_REMOTE, DOMAIN
from .room import CharmRoom


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    room = hass.data[DOMAIN]["rooms"][slugify(str(entry.data[CONF_NAME]))]
    async_add_entities([CharmRemote(room, entry)])


class CharmRemote(RemoteEntity):
    _attr_should_poll = False

    def __init__(self, room: CharmRoom, entry: ConfigEntry) -> None:
        self.room = room
        self._attr_name = f"{room.name} CHaRM Remote"
        self._attr_unique_id = f"{entry.entry_id}_remote"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=f"CHaRM {room.name}",
            manufacturer="CHaRM (community)",
            model="Virtual TV room",
        )

    @property
    def is_on(self) -> bool | None:
        return self.room.is_on

    @property
    def extra_state_attributes(self) -> dict[str, str | None]:
        return {
            "power_quality": self.room.quality,
            "tune_status": self.room.tune_status,
            "tune_detail": self.room.tune_detail,
            "last_channel": self.room.last_channel,
        }

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(self.room.add_listener(self.async_write_ha_state))
        entities = (
            self.room.tv_entity,
            self.room.config[CONF_STREAMER_MEDIA],
            self.room.config[CONF_STREAMER_REMOTE],
        )
        self.async_on_remove(
            async_track_state_change_event(
                self.hass, [entity for entity in entities if entity],
                self._source_changed,
            )
        )

    @callback
    def _source_changed(self, event: Event) -> None:
        self.async_write_ha_state()

    async def async_turn_on(self, **kwargs: object) -> None:
        await self.room.async_power_on()

    async def async_turn_off(self, **kwargs: object) -> None:
        await self.room.async_power_off()

    async def async_send_command(
        self, command: Iterable[str], **kwargs: object,
    ) -> None:
        for key in command:
            await self.room.async_send_key(key)
