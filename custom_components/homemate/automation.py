"""Small, opt-in Home Assistant state rules for scenes and household tasks."""
import asyncio
import logging
import math
import time
from uuid import uuid4

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import Context
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change
from homeassistant.helpers.storage import Store
from .family import grants, KEY as FAMILY
from homeassistant.util import dt as dt_util

KEY = "homemate_automation"
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_LOGGER = logging.getLogger(__name__)
TEXT = vol.All(str, vol.Strip, vol.Length(min=1, max=120))
RULE = {
    vol.Required("name"): TEXT,
    vol.Optional("stock"): vol.In(["low"]),
    vol.Optional("source"): cv.entity_id,
    vol.Optional("at"): vol.All(str, vol.Match(r"^(?:[01][0-9]|2[0-3]):[0-5][0-9]$")),
    vol.Optional("days"): vol.In(("all", "week", "weekend", *WEEKDAYS)),
    vol.Optional("op"): vol.In(["is", "below", "above"]),
    vol.Optional("value"): TEXT,
    vol.Optional("condition"): cv.entity_id,
    vol.Optional("equals"): TEXT,
    vol.Optional("scene"): cv.entity_id,
    vol.Optional("task"): TEXT,
    vol.Optional("person"): cv.entity_id,
    vol.Optional("review", default="default"): vol.In(["default", "yes", "photo", ""]),
}


def matches(rule, before, after):
    if not before or not after or before.state == after.state:
        return False
    old, new = before.state, after.state
    if {old, new} & {"unknown", "unavailable"}:
        return False
    if rule["op"] == "is":
        return new == rule["value"]
    try:
        start, end, limit = map(float, (old, new, rule["value"]))
    except ValueError:
        return False
    if not all(map(math.isfinite, (start, end, limit))):
        return False
    return start >= limit > end if rule["op"] == "below" else start <= limit < end


def task_owner(hass, user):
    post = hass.data.get("postmate", {}).get("mate")
    if post and "tasks" in grants(hass, user) and post.book.settings["tasks"]:
        person = post.person(user.id)
        if person and person not in post.book.settings["kids"]:
            return post, person
    raise ValueError("Opgaver kræver TaskMate og en voksen person med adgang til opgaver.")


def validate(hass, user, rule):
    trigger = rule.keys() & {"stock", "at", "days", "source", "op", "value"}
    if "stock" in trigger and ("scene" in rule or "task" not in rule or user.id not in hass.data[FAMILY][1]):
        raise ValueError("Lav beholdning kræver en familieprofil og kan kun oprette en opgave.")
    if trigger not in ({"stock"}, {"at", "days"}, {"source", "op", "value"}):
        raise ValueError("Vælg en enhedsændring eller et tidspunkt.")
    if not ("scene" in rule or "task" in rule) or ("condition" in rule) != ("equals" in rule):
        raise ValueError("Vælg en handling og udfyld eventuelle betingelser.")
    for key in ("source", "condition", "scene", "person"):
        if key in rule and (not hass.states.get(rule[key]) or not user.permissions.check_entity(rule[key], "control" if key == "scene" else "read")):
            raise ValueError("En valgt enhed mangler.")
    if "source" in rule and rule["op"] != "is":
        try:
            if not math.isfinite(float(rule["value"])):
                raise ValueError
        except ValueError:
            raise ValueError("Angiv en talgrænse med punktum som decimaltegn.") from None
    if "scene" in rule:
        if not rule["scene"].startswith("scene."):
            raise ValueError("Vælg en Home Assistant-scene.")
    if "task" in rule:
        task_owner(hass, user)
        if len(rule["task"].splitlines()) != 1 or not rule.get("person", "").startswith("person."):
            raise ValueError("Vælg en person og skriv én opgave.")


def effect(rule):
    """Compare actions and triggers independently of titles and runtime metadata."""
    keys = ("stock", "at", "days", "source", "op", "value", "condition", "equals", "scene", "task", "person")
    values = {key: rule[key] for key in keys if key in rule}
    if rule.get("op") in ("above", "below"):
        values["value"] = float(rule["value"])
    if "task" in rule:
        values["review"] = rule.get("review", "default")
    return values


def check_duplicate(rows, user, rule):
    signature = effect(rule)
    for existing in rows:
        if existing["user"] == user.id and existing["enabled"] and effect(existing) == signature:
            raise ValueError("Du har allerede en aktiv regel med samme start, betingelse og handling.")


class Rules:
    def __init__(self, hass, store, rows):
        self.hass, self.store, self.rows = hass, store, rows
        self.lock = asyncio.Lock()
        self.timer = None
        self.unsubscribe = None
        self.last = {}
        self.results = {}
        self.last_slot = {}
        self.tasks_lock = asyncio.Lock()
        self.entry = None

    def stop(self):
        if self.timer:
            self.timer()
            self.timer = None
        if self.unsubscribe:
            self.unsubscribe()
            self.unsubscribe = None
        self.entry = None

    def listen(self, entry):
        self.stop()
        self.entry = entry
        sources = {r["source"] for r in self.rows if r["enabled"] and "source" in r}
        if any(r["enabled"] and "at" in r for r in self.rows):
            self.timer = async_track_time_change(self.hass, self.tick, second=0)
        if sources:
            self.unsubscribe = async_track_state_change_event(self.hass, sources, self.event)

    async def tick(self, now):
        day = "week" if now.weekday() < 5 else "weekend"
        accepted = ("all", day, WEEKDAYS[now.weekday()])
        await self.run(lambda r: r.get("at") == now.strftime("%H:%M") and r["days"] in accepted,
                       slot=now.strftime("%Y-%m-%d %H:%M"))

    async def event(self, event):
        data = event.data
        await self.run(lambda r: r.get("source") == data["entity_id"]
                       and matches(r, data["old_state"], data["new_state"]))

    async def run(self, triggered, *, slot=None):
        for rule in self.rows:
            if not self.entry or not rule["enabled"] or not triggered(rule):
                continue
            key = rule["id"]
            # The local hour can repeat when daylight saving time ends.
            if slot and self.last_slot.get(key) == slot:
                continue
            now = time.monotonic()
            if now - self.last.get(key, -60) < 60:
                continue
            self.last[key] = now
            try:
                user = await self.hass.auth.async_get_user(rule["user"])
                if not self.entry or not any(r is rule for r in self.rows):
                    continue
                if not user or not user.is_active or "automation" not in grants(self.hass, user):
                    raise ValueError("Ejeren mangler adgang til AutomationMate.")
                validate(self.hass, user, rule)
                if "condition" in rule and not self.hass.states.is_state(rule["condition"], rule["equals"]):
                    self.last.pop(key, None)
                    continue
                if slot:
                    self.last_slot[key] = slot
                result = await self.execute(rule, user)
                if "scene" in rule and "task" in rule:
                    result = "Scene aktiveret · " + result
            except ValueError as err:
                result = str(err)
            except Exception:
                _LOGGER.exception("AutomationMate kunne ikke køre regel %s", key)
                result = "Fejl ved udførelse. Kontrollér Home Assistant-loggen."
            if rule not in self.rows:
                continue
            self.results[key] = dt_util.now().strftime("%d/%m %H:%M") + " · " + result

    async def execute(self, rule, user):
        if "scene" in rule:
            await self.hass.services.async_call(
                "scene", "turn_on", {"entity_id": rule["scene"]},
                blocking=True, context=Context(user_id=user.id))
            if "task" not in rule:
                return "Scene aktiveret"
        async with self.tasks_lock:
            if (not self.entry or not any(r is rule for r in self.rows) or not user.is_active
                    or "automation" not in grants(self.hass, user)):
                return "Opgave sprunget over efter ændring af regel eller adgang"
            try:
                validate(self.hass, user, rule)
                return await self.create_task(rule, user)
            except Exception:
                if "scene" not in rule:
                    raise
                _LOGGER.warning("Opgave fejlede efter scene for regel %s", rule["id"])
                return "Opgave kunne ikke bekræftes. Kontrollér TaskMate før nyt forsøg."

    async def create_task(self, rule, user):
        post, owner = task_owner(self.hass, user)
        if any(not t["done"] and t["text"] == rule["task"] and rule["person"] in t["who"]
               for t in post.book.tasks.values()):
            return "Opgaven er allerede åben"
        await post.save_task({"text": rule["task"], "who": [rule["person"]],
                              "day": post.today.isoformat(), "review": rule["review"]}, owner)
        return "Opgave oprettet"


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = Rules(hass, store, await store.async_load() or [])
    websocket_api.async_register_command(hass, rules)


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/rules",
    vol.Required("action"): vol.In(["list", "add", "toggle", "pause", "enable", "remove"]),
    vol.Optional("key"): str,
    vol.Optional("rule"): RULE,
})
@websocket_api.async_response
async def rules(hass, connection, msg):
    engine = hass.data[KEY]
    user = connection.user
    def allowed():
        if engine.entry and user.is_active and "automation" in grants(hass, user):
            return True
        connection.send_error(msg["id"], "denied", "Kræver adgang til AutomationMate og aktiv HomeMate.")
        return False

    async with engine.lock:
        if not allowed():
            return
        rows = list(engine.rows)
        try:
            if msg["action"] == "add":
                if len(rows) >= 50 or "rule" not in msg:
                    raise ValueError("Angiv en regel. Der er plads til 50 regler.")
                validate(hass, user, msg["rule"])
                check_duplicate(rows, user, msg["rule"])
                rows.append(dict(msg["rule"], id=uuid4().hex, enabled=True, user=user.id))
            elif msg["action"] != "list":
                row = next((r for r in rows if r["id"] == msg.get("key")), None)
                if not row:
                    raise ValueError("Reglen findes ikke længere.")
                if msg["action"] == "remove":
                    rows.remove(row)
                else:
                    enabled = not row["enabled"] if msg["action"] == "toggle" else msg["action"] == "enable"
                    if enabled and not row["enabled"]:
                        if row["user"] != user.id:
                            raise ValueError("Kun opretteren kan aktivere reglen igen.")
                        validate(hass, user, row)
                        check_duplicate(rows, user, row)
                    rows[rows.index(row)] = dict(row, enabled=enabled)
            if rows != engine.rows:
                await engine.store.async_save(rows)
                engine.rows = rows
                if msg["action"] == "remove":
                    engine.last.pop(row["id"], None)
                    engine.last_slot.pop(row["id"], None)
                    engine.results.pop(row["id"], None)
                if engine.entry:
                    engine.listen(engine.entry)
        except ValueError as err:
            connection.send_error(msg["id"], "invalid", str(err))
            return
        if not allowed():
            return
        connection.send_result(msg["id"], [
            {**{k: v for k, v in r.items() if k != "user"}, "result": engine.results.get(r["id"])}
            for r in rows])
