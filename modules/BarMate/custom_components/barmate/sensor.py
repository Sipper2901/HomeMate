"""Tal om baren til dashboards og automatiseringer."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import BarMateEntry
from .entity import BarMateEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: BarMateEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    mate = entry.runtime_data
    async_add_entities(
        [
            DrinksSensor(mate, "drinks"),
            BottlesSensor(mate, "bottles"),
            LowSensor(mate, "low"),
            ValueSensor(mate, "value"),
        ]
    )


class DrinksSensor(BarMateEntity, SensorEntity):
    """Hvor mange drinks kan laves nu?"""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"drinks"})

    @property
    def native_value(self) -> int:
        return len(self.mate.ready())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"drinks": [self.mate.title(r) for r in self.mate.ready()]}


class BottlesSensor(BarMateEntity, SensorEntity):
    """Antal flasker med alkohol."""

    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int:
        return self.mate.bar.count()


class LowSensor(BarMateEntity, SensorEntity):
    """Flasker og varer, der er ved at være tomme."""

    _attr_state_class = SensorStateClass.MEASUREMENT
    _unrecorded_attributes = frozenset({"items"})

    @property
    def native_value(self) -> int:
        return len(self.mate.bar.low())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"items": [i["name"] for i in self.mate.bar.low()]}


class ValueSensor(BarMateEntity, SensorEntity):
    """Hvad indholdet er værd, regnet ud fra de priser, der er skrevet ind."""

    _attr_device_class = SensorDeviceClass.MONETARY
    _attr_state_class = SensorStateClass.TOTAL

    @property
    def native_unit_of_measurement(self) -> str:
        return self.hass.config.currency

    @property
    def native_value(self) -> int:
        return self.mate.bar.value()
