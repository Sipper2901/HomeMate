"""Opgaverne som en huskeliste, så de kan krydses af alle steder i Home Assistant."""

from __future__ import annotations

from homeassistant.components.todo import (
    TodoItem,
    TodoItemStatus,
    TodoListEntity,
    TodoListEntityFeature,
)
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .book import BookError
from .const import DOMAIN
from .coordinator import FixMateEntry
from .entity import FixMateEntity


async def async_setup_entry(
    hass: HomeAssistant, entry: FixMateEntry, async_add_entities: AddConfigEntryEntitiesCallback
) -> None:
    async_add_entities([FixMateTodo(entry.runtime_data, "tasks")])


class FixMateTodo(FixMateEntity, TodoListEntity):
    _attr_supported_features = (
        TodoListEntityFeature.CREATE_TODO_ITEM
        | TodoListEntityFeature.UPDATE_TODO_ITEM
        | TodoListEntityFeature.SET_DUE_DATE_ON_ITEM
    )

    @property
    def todo_items(self) -> list[TodoItem]:
        book = self.mate.book
        rows = [
            TodoItem(
                uid=key,
                summary=book.title(key),
                status=TodoItemStatus.NEEDS_ACTION,
                due=book.due(key),
            )
            for key, task in book.tasks.items()
            if not task["closed"]
        ]
        return sorted(rows, key=lambda i: (i.due is None, i.due and i.due.isoformat(), i.summary))

    async def async_create_todo_item(self, item: TodoItem) -> None:
        """En opgave, der kun skal laves én gang, og ikke hører til en ting."""
        today = self.mate.today
        due = item.due.isoformat()[:10] if item.due else today.isoformat()
        try:
            self.mate.book.save_task({"name": item.summary, "next": due}, today)
        except BookError as err:
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key=str(err)
            ) from err
        await self.mate.changed()

    async def async_update_todo_item(self, item: TodoItem) -> None:
        book, key = self.mate.book, item.uid or ""
        if key not in book.tasks or book.tasks[key]["closed"]:
            raise ServiceValidationError(translation_domain=DOMAIN, translation_key="gone")
        if item.status == TodoItemStatus.COMPLETED:
            await self.mate.done(key)
            return
        due, task = book.due(key), book.tasks[key]
        fields = {}
        if item.due and (not due or item.due.isoformat()[:10] != due.isoformat()):
            fields["next"] = item.due.isoformat()[:10]
        if item.summary and item.summary != (title := book.title(key)):
            # Listen viser "Ovn: Rens", men opgaven hedder kun "Rens"
            fields["name"] = item.summary.removeprefix(title.removesuffix(task["name"]))
        if fields:
            try:
                book.save_task({**task, "id": key, **fields}, self.mate.today)
            except BookError as err:
                raise ServiceValidationError(
                    translation_domain=DOMAIN, translation_key=str(err)
                ) from err
            await self.mate.changed()
