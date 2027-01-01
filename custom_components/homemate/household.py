"""Aggregate household data without sharing personal BudgetMate entries."""
import asyncio
from datetime import timedelta

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .family import grants

KEY = "homemate_household"
AMOUNT = vol.All(int, vol.Range(min=0, max=100_000_000))


def activity(post, today):
    book = post.book
    monday = today - timedelta(days=today.weekday())
    weeks = [dict(start=(monday - timedelta(weeks=i)).isoformat(), count=0, xp=0)
             for i in range(3, -1, -1)]
    scores = {}
    for row in book.stars:
        if row["wait"] or not row["task"] or not weeks[0]["start"] <= row["day"] <= today.isoformat():
            continue
        week = next(w for w in reversed(weeks) if w["start"] <= row["day"])
        week["count"] += 1
        week["xp"] += row["xp"]
        if week is weeks[-1] and row["who"] in book.settings["players"]:
            scores[row["who"]] = scores.get(row["who"], 0) + 1
    team = book.team(today)
    goal = None
    if team:
        have = team["who"].values()
        goal = dict(title=team["text"][0], target=team["n"], count=sum(have),
                    missing=sum(n == 0 for n in have), won=team["won"], points=team["points"])
    return dict(weeks=weeks, goal=goal, scores=[
        dict(name=post.name(person) or "Spiller", count=count)
        for person, count in sorted(scores.items(), key=lambda pair: -pair[1])])


def spending(menu, today):
    end = today
    rows = []
    for _ in range(3):
        start = end.replace(day=1)
        total, receipts, estimates = menu.ledger.spent_between(start, end)
        rows.append(dict(month=start.strftime("%Y-%m"), total=round(total * 100),
                         receipts=round(receipts * 100), estimates=round(estimates * 100)))
        end = start - timedelta(days=1)
    return rows


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = (store, await store.async_load() or {}, asyncio.Lock())
    websocket_api.async_register_command(hass, household)


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/household",
    vol.Optional("budget"): {vol.Required("limit"): AMOUNT, vol.Required("fixed"): AMOUNT,
                             vol.Required("revision"): int},
    vol.Optional("tablet"): bool,
})
@websocket_api.async_response
async def household(hass, connection, msg):
    store, saved, lock = hass.data[KEY]
    async with lock:
        rights = grants(hass, connection.user)
        finance = "budget" in rights and not msg.get("tablet")
        if "homemate_record" not in hass.data or ("budget" in msg and not finance):
            connection.send_error(msg["id"], "denied", "Du har ikke adgang til fælles budget.")
            return
        if "budget" in msg:
            values = msg["budget"]
            if values["revision"] != saved.get("revision", 0):
                connection.send_error(msg["id"], "conflict", "Budgettet er ændret. Hent det igen.")
                return
            updated = dict(values, revision=values["revision"] + 1)
            await store.async_save(updated)
            saved.update(updated)
        today = dt_util.now().date()
        result = {}
        if finance:
            result["budget"] = {"limit": 0, "fixed": 0, "revision": 0, **saved}
            entries = hass.config_entries.async_loaded_entries("menumate")
            menu = entries[0].runtime_data if entries else None
            if hasattr(getattr(menu, "ledger", None), "spent_between"):
                result["months"] = spending(menu, today)
        post = hass.data.get("postmate", {}).get("mate")
        if "statistics" in rights and post and post.book.settings["tasks"]:
            result["activity"] = activity(post, today)
        connection.send_result(msg["id"], result)
