"""Opgaver og garantier i Home Assistants kalender."""

from __future__ import annotations

from datetime import date, datetime, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.util import dt as dt_util

from .coordinator import FixMateEntry
from .entity import FixMateEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: FixMateEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([FixMateCalendar(entry.runtime_data, "plan")])


class FixMateCalendar(FixMateEntity, CalendarEntity):
    def _events(self) -> list[CalendarEvent]:
        book = self.mate.book
        danish = (self.hass.config.language or "en").startswith("da")
        rows = [
            (day, f"🔧 {book.title(k)}", book.tasks[k]["note"])
            for k in book.tasks
            if (day := book.due(k))
        ]
        labels = {
            "warranty": "🛡️ {}: Garantien udløber" if danish else "🛡️ {}: Warranty ends",
            "claims": "⚖️ {}: Reklamation udløber" if danish else "⚖️ {}: Right to claim ends",
        }
        rows += [
            (day, labels[what].format(book.things[k]["name"]), "")
            for k in book.things
            for what, day in book.ends(k).items()
            if day
        ]
        ends = self.mate.say
        rows += [
            (day, f"📑 {ends('contract_plan', name=r['name'])}", r["note"])
            for r in book.contracts.values()
            if (day := book.last_call(r)) and r["kept"] != r["until"]
        ]
        rows += [
            (date.fromisoformat(r["until"]), f"🎁 {ends('card_week', name=r['name'])}", r["note"])
            for r in book.cards.values()
            if r["until"] and r["left"] != 0
        ]
        rows += [
            (date.fromisoformat(r["check"]), f"🚗 {ends('check', name=r['name'])}", r["note"])
            for r in book.cars.values()
            if r["check"]
        ]
        return [
            CalendarEvent(start=d, end=d + timedelta(days=1), summary=s, description=n or None)
            for d, s, n in sorted(rows, key=lambda r: r[:2])
        ]

    @property
    def event(self) -> CalendarEvent | None:
        today = self.mate.today
        return next((e for e in self._events() if e.end > today), None)

    async def async_get_events(
        self, hass: HomeAssistant, start_date: datetime, end_date: datetime
    ) -> list[CalendarEvent]:
        first, last = dt_util.as_local(start_date), dt_util.as_local(end_date)
        return [
            e
            for e in self._events()
            if dt_util.start_of_local_day(e.start) < last
            and dt_util.start_of_local_day(e.end) > first
        ]
