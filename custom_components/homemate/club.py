"""Familiedata. Udsend kun et signal, aldrig et fælles datasvar."""
from copy import deepcopy
from datetime import date, timedelta
import re
from uuid import uuid4

import voluptuous as vol
from homeassistant.components import websocket_api as ws
from homeassistant.core import callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect, async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.util import dt

from . import automation, family, wallet, kitchen, notify, organizer

KEY = "homemate_club"
SIGNAL = "homemate_refresh"
ACTIONS = organizer.OPS | kitchen.OPS | wallet.OPS | {"challenge", "step", "care", "done", "comment", "react", "event", "room", "remove"}


def require(ok, reason="Handlingen er ikke tilladt."):
    if not ok:
        raise ValueError(reason)


def field(p, key="name", limit=80):
    value = p.get(key)
    require(isinstance(value, str) and 0 < len(value.strip()) <= limit, "Kontrollér tekst og længde.")
    return value.strip()


def number(p, key, maximum=100000):
    value = p.get(key)
    require(type(value) is int and 0 < value <= maximum, "Angiv et positivt heltal inden for grænsen.")
    return value


def day(p):
    return date.fromisoformat(field(p, "day", 10)).isoformat()


def add(rows, **values):
    require(len(rows) < 300, "Listen er fuld. Fjern en post først.")
    row = dict(id=uuid4().hex, **values)
    rows.insert(0, row)
    return row


def find(rows, p):
    row = next((r for r in rows if r["id"] == p.get("id")), None)
    require(row is not None, "Posten findes ikke længere.")
    return row


def change(data, uid, members, rights, op, p, today):
    mine = data.setdefault("users", {}).setdefault(uid, {})
    if op in organizer.OPS:
        return organizer.change(data, uid, members, rights, op, p, today)
    if op in kitchen.OPS:
        return kitchen.change(data, uid, members, rights, op, p, today)
    if op in wallet.OPS:
        return wallet.change(data, uid, members, rights, op, p, today)
    if op == "room":
        mine["room"] = {k: number(p, k, 4) for k in ("place", "item")}
        return
    shared = op != "event" or p.get("shared") is True
    if op == "remove" and p.get("private") is True:
        shared = False
    if shared:
        require(uid in members, "Vælg en familieprofil først.")
    rows = (data if shared else mine).setdefault("rows", [])
    if op in ("challenge", "care", "event"):
        extra = {}
        if op == "challenge":
            require("tasks" in rights)
            extra = dict(target=number(p, "target", 100), reward=field(p, "reward"), steps=[])
        else:
            extra = dict(day=day(p))
            if not shared and any(r["name"] == field(p) and r["day"] == extra["day"] for r in rows):
                return
        add(rows, type=op, owner=uid, name=field(p), created=today, **extra)
        return
    row = find(rows, p)
    if op == "remove":
        require(row["owner"] == uid or "family" in rights)
        rows.remove(row)
    elif op == "done":
        require(row["type"] == "care" and "done" not in row, "Pasningen er allerede registreret.")
        row.update(done=members[uid], finished=today)
    elif op == "step":
        require(row["type"] == "challenge" and len(row["steps"]) < row["target"])
        require([uid, today] not in row["steps"], "Du har allerede bidraget i dag.")
        row["steps"].append([uid, today])
        if len(row["steps"]) == row["target"]:
            data["xp"] = data.get("xp", 0) + 10 * row["target"]
            for player, _ in row["steps"]:
                account = data["users"].setdefault(player, {})
                account["xp"] = account.get("xp", 0) + 10
                medals = account.setdefault("medals", [])
                if not medals or medals[0]["id"] != row["id"]:
                    medals.insert(0, dict(id=row["id"], name=row["name"], day=today))
                    del medals[100:]
    elif op == "comment":
        notes = row.setdefault("notes", [])
        notes.append([members[uid], field(p, "text", 240)])
        del notes[:-30]
    elif op == "react":
        likes = row.setdefault("likes", [])
        if uid in likes:
            likes.remove(uid)
        else:
            likes.append(uid)
    else:
        raise ValueError("Ukendt handling.")


def snapshot(data, uid, members, rights, pets, view="all"):
    mine = data.get("users", {}).get(uid, {})
    if view == "wall_setup":
        return {"room": mine.get("room"), "rows": []}
    if view in ("wallmate", "wall_count"):
        wall = {"rows": [], "kitchen": [], "member": uid in members}
        if uid in members:
            today = dt.now().date().isoformat()
            for row in data.get("rows", []):
                if row["type"] == "care" and not row.get("done"):
                    wall["rows"].append({"type":"care", "day":row["day"], "name":row["name"]})
            for row in data.get("kitchen", []):
                if row["type"] == "plan" and row["day"] >= today:
                    wall["kitchen"].append({"type":"plan", "day":row["day"], "name":row["name"]})
        if view == "wall_count":
            return {"tasks":len(wall["rows"]), "meals":len(wall["kitchen"]), "member":wall["member"]}
        return wall
    result = dict(personal=mine.get("rows", []), room=mine.get("room"), member=uid in members,
                  points=mine.get("xp", 0), medals=mine.get("medals", []), rows=[], visits=[])
    if uid in members:
        if view in organizer.TOPICS or view == "all":
            result["lists"] = organizer.snapshot(data, uid, members, rights, view)
        if view in ("kitchen", "widgets", "all"):
            result["kitchen"] = kitchen.snapshot(data, uid, members, rights)
        if view in ("wrapped", "all") and "statistics" in rights:
            result["summary"] = totals(data, dt.now().date())
        if view in ("money", "wishes", "all"):
            details = wallet.snapshot(data, uid, members, rights)
            if view == "money":
                details.pop("wishes")
            elif view == "wishes":
                details = {"wishes": details["wishes"]}
            result.update(details)
        result["xp"] = data.get("xp", 0)
        if view not in ("all", "room", "widgets", "challenge", "care", "events"):
            return result
        for row in data.get("rows", []):
            if view in ("challenge", "care", "events") and row["type"] != ("event" if view == "events" else view):
                continue
            public = {k: v for k, v in row.items() if k not in ("owner", "likes", "steps")}
            public.update(author=members.get(row["owner"], "Tidligere medlem"),
                          remove=row["owner"] == uid or "family" in rights,
                          likes=len(row.get("likes", [])), liked=uid in row.get("likes", []),
                          count=len(row.get("steps", [])))
            result["rows"].append(public)
        if view not in ("all", "room"):
            return result
        for key, name in members.items():
            room = data.get("users", {}).get(key, {}).get("room")
            if key != uid and key in pets and room:
                result["visits"].append(dict(name=name, pet=pets[key], room=room))
    return result


TOPICS = {**organizer.TOPICS, "challenge": "Holdånd", "step": "Holdånd", "care": "PetMate", "done": "PetMate",
          "dish": "MenuMate", "plan": "MenuMate", "leftover": "MenuMate", "event": "Nedtællinger"}


def totals(data, today):
    result = {}
    for key, counts in data.get("history", {}).items():
        if 0 <= (today - date.fromisoformat(key)).days < 28:
            for topic, amount in counts.items():
                result[topic] = result.get(topic, 0) + amount
    return result


def record(data, op, payload, today):
    topic = TOPICS.get(op)
    if not topic or (op == "event" and payload.get("shared") is not True):
        return None
    history = data.setdefault("history", {})
    oldest = (today - timedelta(days=27)).isoformat()
    for key in list(history):
        if key < oldest:
            del history[key]
    counts = history.setdefault(today.isoformat(), {})
    counts[topic] = counts.get(topic, 0) + 1
    return topic


def family_week(data, uid, members, sources, now):
    """Et kort ugeoverblik uden personnavne, adresser eller private titler."""
    require(uid in members)
    require(sources and set(sources) <= {"rides", "meals", "birthday", "inventory", "travel"})
    require(all(v is True for v in sources.values()))
    days = [(now.date()+timedelta(days=i)).isoformat() for i in range(7)]
    rows = []
    if "rides" in sources:
        for r in data.get("rides", []):
            if r["day"] not in days or (r["day"] == days[0] and r["at"] < now.strftime("%H:%M")):
                continue
            mine = r["driver"] == uid
            if mine or (r["driver"] not in members and uid not in r["declined"]):
                rows.append(dict(source="rides", day=r["day"], time=r["at"], mine=mine, kind=r["kind"]))
    if "meals" in sources:
        for r in data.get("kitchen", []):
            if r["type"] == "plan" and r["day"] in days:
                rows.append(dict(source="meals", day=r["day"], count=r["done"].count(False)))
    if {"birthday", "inventory", "travel"} & sources.keys():
        counts = {}
        dates = {d[5:]:d for d in days}
        for r in data.get("lists", []):
            kind = r["type"]
            if kind not in sources:
                continue
            if kind == "birthday":
                when = dates.get(r["day"][5:])
            elif kind == "inventory" and r["qty"] <= r["minimum"]:
                when = days[0]
            elif kind == "travel" and r["day"] in days:
                when = r["day"]
            else:
                continue
            if when:
                counts[kind, when] = counts.get((kind, when), 0) + 1
        rows.extend(dict(source=kind, day=when, count=n) for (kind, when), n in counts.items())
    return {"week": rows}


def ride_change(data, uid, members, rights, payload, when, today):
    """En tur er fælles. Et afslag er kun synligt for den, der gav det."""
    require(uid in members)
    rows = data.setdefault("rides", [])
    action = payload.get("action")
    if action == "offer":
        require("tasks" in rights)
        kind = field(payload, "kind")
        require(kind in ("Aflevering", "Afhentning"))
        at = field(payload, "at", 5)
        require(re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", at))
        name = field(payload)
        require(not any(r["day"] == when and r["at"] == at and r["kind"] == kind
                        and r["name"].casefold() == name.casefold() for r in rows),
                "Den tur findes allerede.")
        rows[:] = [r for r in rows if r["day"] >= today]
        add(rows, day=when, at=at, name=name, kind=kind, owner=uid, driver=None, declined=[], revision=1)
        return
    row = find(rows, payload)
    require(row["day"] == when and row["revision"] == number(payload, "revision"),
            "Turen er ændret. Hent den igen.")
    driver = row["driver"] if row["driver"] in members else None
    if action == "cancel":
        require(uid == row["owner"] or "family" in rights)
        rows.remove(row)
        return
    if action == "accept":
        require(driver is None, "En anden har allerede taget turen.")
        row["driver"] = uid
        row["revision"] += 1
        row["declined"] = []
    elif action == "release":
        require(driver == uid)
        row["driver"] = None
        row["revision"] += 1
    elif action in ("decline", "reconsider"):
        require(driver is None)
        if action == "decline" and uid not in row["declined"]:
            row["declined"].append(uid)
        elif action == "reconsider" and uid in row["declined"]:
            row["declined"].remove(uid)
    else:
        raise ValueError("Ukendt svar.")


def ride_snapshot(data, uid, members, rights, when):
    require(uid in members)
    rows = []
    for row in data.get("rides", []):
        if row["day"] != when:
            continue
        rows.append(dict(id=row["id"], kind=row["kind"], at=row["at"], name=row["name"],
                         revision=row["revision"], driver=members.get(row["driver"]),
                         mine=row["driver"] == uid, declined=uid in row["declined"],
                         cancel=uid == row["owner"] or "family" in rights))
    return dict(day=when, offer="tasks" in rights, rides=sorted(rows, key=lambda r: r["at"]))


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = (store, await store.async_load() or {})
    for cmd in (club, watch):
        ws.async_register_command(hass, cmd)


@ws.websocket_command({vol.Required("type"): "homemate/watch"})
@callback
def watch(hass, connection, msg):
    @callback
    def changed(only=None, exclude=None):
        if (only and only != connection.user.id) or connection.user.id == exclude:
            return
        connection.send_message(ws.event_message(msg["id"], {}))

    connection.subscriptions[msg["id"]] = async_dispatcher_connect(hass, SIGNAL, changed)
    connection.send_result(msg["id"])


async def active_members(hass, profiles):
    return {user.id: profiles[user.id] for user in await hass.auth.async_get_users()
            if user.is_active and not user.system_generated and user.id in profiles}


@ws.websocket_command({
    vol.Required("type"): "homemate/club",
    vol.Optional("view"): vol.All(str, vol.Length(max=32)),
    vol.Optional("op"): vol.In(ACTIONS | {"ride"}),
    vol.Optional("payload"): dict,
})
@ws.async_response
async def club(hass, connection, msg):
    user = connection.user
    uid = user.id
    _, profiles, lock = hass.data[family.KEY]
    async with lock:
        members = await active_members(hass, profiles)
        rights = family.grants(hass, user)
        store, data = hass.data[KEY]
        if not user.is_active or user.system_generated:
            connection.send_error(msg["id"], "denied", "Inaktiv konto")
            return
        view = msg.get("view")
        if msg.get("op") == "ride" and view != "rides":
            connection.send_error(msg["id"], "denied", "Vælg en dag først.")
            return
        if view == "pantry":
            try:
                require(uid in members and "op" not in msg)
                result = kitchen.pantry(data, msg.get("payload", {}))
            except (ValueError, KeyError, TypeError):
                connection.send_error(msg["id"], "denied", "Kan ikke tjekke lageret.")
                return
            connection.send_result(msg["id"], result)
            return
        if view == "family_week":
            try:
                require("op" not in msg)
                result = family_week(data, uid, members, msg.get("payload", {}), dt.now())
            except ValueError:
                connection.send_error(msg["id"], "denied", "Ugen er ikke tilgængelig.")
                return
            connection.send_result(msg["id"], result)
            return
        if view in ("meal", "rides"):
            # Afgræns opslaget til én dag og send aldrig resten af familiens data.
            try:
                require(uid in members and ("op" not in msg or (view == "rides" and msg["op"] == "ride")))
                when = day(msg.get("payload", {}))
                today = dt.now().date()
                require(today <= date.fromisoformat(when) <= today + timedelta(days=6))
            except (ValueError, TypeError):
                connection.send_error(msg["id"], "denied", "Dagen er ikke tilgængelig.")
                return
            if view == "meal":
                connection.send_result(msg["id"], kitchen.meal(data, when))
                return
            if msg.get("op"):
                updated = {**data, "rides": deepcopy(data.get("rides", []))}
                try:
                    ride_change(updated, uid, members, rights, msg["payload"], when, today.isoformat())
                except ValueError as err:
                    connection.send_error(msg["id"], "invalid", str(err))
                    return
                await store.async_save(updated)
                hass.data[KEY] = (store, updated)
                data = updated
                private = msg["payload"].get("action") in ("decline", "reconsider")
                async_dispatcher_send(hass, SIGNAL, uid if private else None)
                members = await active_members(hass, profiles)
                rights = family.grants(hass, user)
                if uid not in members or not user.is_active or user.system_generated:
                    connection.send_error(msg["id"], "denied", "Dagen er ikke tilgængelig.")
                    return
            connection.send_result(msg["id"], ride_snapshot(data, uid, members, rights, when))
            return
        if op := msg.get("op"):
            updated = deepcopy(data)
            try:
                change(updated, uid, members, rights, op, msg.get("payload", {}), dt.now().date().isoformat())
            except (ValueError, TypeError, KeyError) as err:
                connection.send_error(msg["id"], "invalid", str(err) if isinstance(err, ValueError) else "Kontrollér felterne.")
                return
            low = False
            if op == "stock":
                before = find(data["lists"], msg["payload"])
                after = find(updated["lists"], msg["payload"])
                low = before["qty"] > before["minimum"] >= after["qty"]
            topic = record(updated, op, msg.get("payload", {}), dt.now().date())
            await store.async_save(updated)
            hass.data[KEY] = (store, updated)
            data = updated
            if low and (engine := hass.data.get(automation.KEY)):
                hass.async_create_task(engine.run(lambda rule: rule.get("stock") == "low"))
            if topic and "homemate_record" in hass.data:
                hass.async_create_task(notify.family_update(hass, topic, uid))
            private = op == "goal" or (op == "event" and not topic) or (
                op == "remove" and msg.get("payload", {}).get("private") is True)
            excluded = find(data["wishes"], msg["payload"])["owner"] if op == "reserve" else None
            async_dispatcher_send(hass, SIGNAL, uid if private else None, excluded)
            members = await active_members(hass, profiles)
            rights = family.grants(hass, user)
            if not user.is_active or user.system_generated:
                connection.send_error(msg["id"], "denied", "Inaktiv konto")
                return
        connection.send_result(msg["id"], snapshot(data, uid, members, rights, hass.data[family.PETS][1], msg.get("view", "all")))
