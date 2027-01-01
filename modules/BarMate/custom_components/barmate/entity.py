"""Fælles for sensorer og kontakt."""

from __future__ import annotations

from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity import Entity

from .const import DOMAIN, SIGNAL
from .coordinator import BarMate


class BarMateEntity(Entity):
    """Opdaterer sig, når baren ændres."""

    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, mate: BarMate, key: str) -> None:
        self.mate = mate
        self._attr_translation_key = key
        self._attr_unique_id = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, "bar")}, name="BarMate", entry_type=DeviceEntryType.SERVICE
        )

    async def async_added_to_hass(self) -> None:
        self.async_on_remove(async_dispatcher_connect(self.hass, SIGNAL, self.async_write_ha_state))
