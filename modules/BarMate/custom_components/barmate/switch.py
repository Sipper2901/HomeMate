"""Kontakten til baren. Sæt den ind i RoomMates 3D-hus, eller brug den i automatiseringer."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BarMateEntry
from .entity import BarMateEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: BarMateEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([OpenSwitch(entry.runtime_data, "open")])


class OpenSwitch(BarMateEntity, SwitchEntity):
    """Tændt: baren er åben, og den valgte scene er startet."""

    @property
    def is_on(self) -> bool:
        return self.mate.open

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.mate.set_open(True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.mate.set_open(False)
