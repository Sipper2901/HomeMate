"""Hvor mange opgaver der venter, og hvornår den næste er."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import FixMateEntry
from .entity import FixMateEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: FixMateEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    mate = entry.runtime_data
    async_add_entities([Waiting(mate, "waiting"), Next(mate, "next")])


class Waiting(FixMateEntity, SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"tasks"})

    @property
    def native_value(self) -> int:
        return len(self.mate.book.waiting(self.mate.today))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        book = self.mate.book
        return {"tasks": [book.title(k) for k in book.waiting(self.mate.today)]}


class Next(FixMateEntity, SensorEntity):
    _attr_device_class = SensorDeviceClass.DATE

    def _next(self) -> tuple[date, str] | None:
        book = self.mate.book
        rows = [(d, book.title(k)) for k in book.tasks if (d := book.due(k))]
        return min(rows, default=None)

    @property
    def native_value(self) -> date | None:
        return found[0] if (found := self._next()) else None

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"task": found[1] if (found := self._next()) else None}
