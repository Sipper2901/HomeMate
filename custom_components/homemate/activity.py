"""Translate confirmed module changes into ordinary PostMate rewards."""
import asyncio
from hashlib import blake2s
import logging

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.helpers.storage import Store

from .family import grants

KEY = "homemate_activity"
LABELS = {"meal": "Lav aftensmad", "fix": "Vedligehold hjemmet",
          "pet": "Giv kæledyret mad", "bag": "Pak skoletasken"}
_LOGGER = logging.getLogger(__name__)


def apply(mate, rules, source, who, day, reference, done):
    """Deduplicate by confirmed source occurrence, even across restarts."""
    book = mate.book
    if day != mate.today.isoformat() or source not in LABELS:
        return None
    prefix = "hm" + source[0]
    ref = blake2s(f"{source}|{day}|{reference}".encode(), digest_size=8).hexdigest()
    key = prefix + ref[:9]
    previous = next((r for r in book.stars if r["task"] == key and r["day"] == day), None)
    if not done:
        if previous:
            book.take_back(previous["id"])
            return "undo"
        return None
    if (previous or not book.settings["tasks"] or who not in book.settings["players"]
            or source not in rules or not who):
        return None
    if any(r["day"] == day and r["who"] == who and r["task"].startswith(prefix)
           for r in book.stars):
        return None
    values = rules[source]
    task = {"text": LABELS[source], "day": day, "time": "", "by": who,
            "high": False, "stars": values["points"], "xp": values["xp"]}
    return book.award(key, task, who, [who], mate.today, mate.local.hour, minute=mate.local.minute)


class Activities:
    def __init__(self, hass, store, rules):
        self.hass = hass
        self.store = store
        self.rules = rules
        self.lock = asyncio.Lock()

    async def record(self, source, user_id, day, reference, done):
        # A failed optional reward must not make the user repeat the original action.
        try:
            async with self.lock:
                mate = self.hass.data.get("postmate", {}).get("mate")
                if not mate or (done and source not in self.rules):
                    return
                who = mate.person(user_id)
                before = mate._levels()
                result = apply(mate, self.rules, source, who, day, reference, done)
                if not result:
                    return
                mate._cheer(before)
                await mate.changed()
                for row in mate.book.stars:
                    if row["id"] == result:
                        if row["wait"]:
                            mate._ask_star(row)
                        if deliver := self.hass.data.get("homemate_deliver"):
                            deliver(mate, dict(row), "pending" if row["wait"] else "earned")
        except Exception:
            _LOGGER.exception("Kunne ikke registrere TaskMate-belønning for %s", source)


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = Activities(hass, store, await store.async_load() or {})
    websocket_api.async_register_command(hass, settings)


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/activity",
    vol.Optional("rules"): {vol.In(LABELS): {
        vol.Required("points"): vol.All(int, vol.Range(min=0, max=1000)),
        vol.Required("xp"): vol.All(int, vol.Range(min=0, max=500)),
    }},
})
@websocket_api.async_response
async def settings(hass, connection, msg):
    mate = hass.data.get("postmate", {}).get("mate")
    user = connection.user
    if not mate or "xp" not in grants(hass, user) or not mate.pays(user) or mate.person(user.id) in mate.book.settings["kids"]:
        connection.send_error(msg["id"], "denied", "Kræver adgang til XP i RewardMate.")
        return
    activity = hass.data[KEY]
    async with activity.lock:
        if "rules" in msg:
            await activity.store.async_save(msg["rules"])
            activity.rules = msg["rules"]
        connection.send_result(msg["id"], {"rules": activity.rules, "labels": LABELS})
