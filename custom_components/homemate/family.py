"""Family membership is administered per active Home Assistant account."""
import asyncio

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.helpers.storage import Store
from homeassistant.helpers.dispatcher import async_dispatcher_send

KEY = "homemate_family"


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = (store, await store.async_load() or {}, asyncio.Lock())
    websocket_api.async_register_command(hass, family)
    rights = Store(hass, 1, ACCESS, private=True)
    hass.data["homemate_access_store"] = rights
    hass.data[ACCESS] = await rights.async_load() or {}
    hass.data["homemate_grants"] = lambda user: grants(hass, user)
    websocket_api.async_register_command(hass, access)

    board_store = Store(hass, 1, BOARD, private=True)
    hass.data[BOARD] = (board_store, await board_store.async_load() or [])
    websocket_api.async_register_command(hass, board)
    pets = Store(hass, 1, PETS, private=True)
    hass.data[PETS] = (pets, await pets.async_load() or {})
    websocket_api.async_register_command(hass, pet)
    play = Store(hass, 1, PLAY, private=True)
    hass.data[PLAY] = (play, await play.async_load() or {})
    websocket_api.async_register_command(hass, playtime)


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/family",
    vol.Optional("change"): {
        vol.Required("account"): str,
        vol.Required("name"): vol.All(str, vol.Length(max=40)),
    },
})
@websocket_api.async_response
async def family(hass, connection, msg):
    store, saved, lock = hass.data[KEY]
    user = connection.user
    change = msg.get("change")
    async with lock:
        admin = "family" in grants(hass, user)
        if change is not None and not admin:
            connection.send_error(msg["id"], "unauthorized", "Du mangler adgang til familieprofiler.")
            return
        accounts = {u.id: u.name or "Uden navn" for u in await hass.auth.async_get_users()
                    if u.is_active and not u.system_generated}
        if change is not None:
            uid = change["account"]
            name = change["name"].strip()
            if uid not in accounts or (change["name"] and not name):
                connection.send_error(msg["id"], "invalid", "Kontrollér konto og navn.")
                return
            updated = {key: value for key, value in saved.items() if key != uid}
            if name:
                updated[uid] = name
            await store.async_save(updated)
            saved.clear()
            saved.update(updated)
            async_dispatcher_send(hass, 'homemate_refresh')
        result = {"members": []}
        if admin or (user.id in saved and user.id in accounts):
            result["members"] = [
                {"name": saved[uid], "me": uid == user.id}
                for uid in accounts if uid in saved
            ]
        if admin:
            result["accounts"] = [
                {"id": uid, "label": label, "name": saved.get(uid, "")}
                for uid, label in accounts.items()
            ]
        connection.send_result(msg["id"], result)


ACCESS = "homemate_access"
AREAS = {
    "budget": "BudgetMate · se indkøbstal og styre fælles budget",
    "statistics": "Familiestatistik · se spillernavne, ugepoint og holdmål",
    "family": "Familie · opret og fjern profiler",
    "tasks": "TaskMate · opret, fordel og redigér opgaver",
    "xp": "RewardMate · XP, bonusser og udbetalinger",
    "shop": "RewardMate · varer, priser og sortiment",
    "orders": "RewardMate · køb for andre, udlevering og refundering",
    "automation": "AutomationMate · opret og styr regler",
    "servers": "ServerMate · forbindelser, Seerr og serverbeskeder",
    "post": "PostMate · fælles indstillinger og spillerprofiler",
}


def grants(hass, user):
    """Only HA's owner starts with rights. An explicit empty list also binds the owner."""
    if not getattr(user, "is_active", True) or getattr(user, "system_generated", False):
        return []
    saved = hass.data.get(ACCESS, {})
    return saved.get(user.id, list(AREAS) if getattr(user, "is_owner", False) else [])


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/access",
    vol.Optional("account"): str,
    vol.Optional("areas"): [vol.In(AREAS)],
})
@websocket_api.async_response
async def access(hass, connection, msg):
    user = connection.user
    if not user.is_owner:
        connection.send_error(msg["id"], "denied", "Kun ejerkontoen kan fordele rettigheder.")
        return
    async with hass.data[KEY][2]:
        users = [u for u in await hass.auth.async_get_users() if u.is_active and not u.system_generated]
        if "account" in msg or "areas" in msg:
            uid = msg.get("account")
            if uid not in {u.id for u in users} or "areas" not in msg or not set(msg["areas"]) <= AREAS.keys():
                connection.send_error(msg["id"], "invalid", "Kontrollér konto og rettigheder.")
                return
            updated = {**hass.data[ACCESS], uid: sorted(set(msg["areas"]))}
            await hass.data["homemate_access_store"].async_save(updated)
            hass.data[ACCESS] = updated
            async_dispatcher_send(hass, 'homemate_refresh', uid)
            post = hass.data.get("postmate", {}).get("mate")
            if post:
                post.tell()
        connection.send_result(msg["id"], {"labels": AREAS, "accounts": [
            {"id": u.id, "name": u.name or "Uden navn", "areas": grants(hass, u),
             "owner": u.is_owner} for u in users]})

BOARD = "homemate_board"


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/board",
    vol.Optional("post"): {
        vol.Required("kind"): vol.In(["chat", "note", "poll", "important"]),
        vol.Required("text"): vol.All(str, vol.Length(min=1, max=400)),
        vol.Optional("options"): vol.All([vol.All(str, vol.Length(max=60))], vol.Length(max=6)),
    },
    vol.Optional("receipt"): {vol.Required("id"): str, vol.Required("seen"): bool},
    vol.Optional("delete"): str,
    vol.Optional("vote"): {
        vol.Required("id"): str,
        vol.Required("choice"): vol.All(int, vol.Range(min=0, max=5)),
    },
})
@websocket_api.async_response
async def board(hass, connection, msg):
    from datetime import datetime, timezone
    from uuid import uuid4

    _, members, lock = hass.data[KEY]
    store, rows = hass.data[BOARD]
    uid = connection.user.id
    async with lock:
        if uid not in members or not connection.user.is_active or connection.user.system_generated:
            connection.send_error(msg["id"], "unauthorized", "En aktiv familieprofil er nødvendig.")
            return
        if sum(key in msg for key in ("post", "delete", "vote", "receipt")) > 1:
            connection.send_error(msg["id"], "invalid", "Vælg én handling.")
            return
        updated = list(rows)
        if "post" in msg:
            post = msg["post"]
            choices = [s.strip() for s in post.get("options", [])] if post["kind"] == "poll" else []
            text = post["text"].strip()
            if not text or (post["kind"] == "poll" and (
                    len(choices) < 2 or not all(choices) or len(set(choices)) != len(choices))):
                connection.send_error(msg["id"], "invalid", "Skriv tekst og forskellige svar til afstemningen.")
                return
            updated.insert(0, dict(id=uuid4().hex, author=uid, name=members[uid],
                                   created=datetime.now(timezone.utc).isoformat(),
                                   kind=post["kind"], text=text, options=choices, votes={}))
            updated = updated[:100]
        elif "receipt" in msg:
            receipt = msg["receipt"]
            row = next((r for r in rows if r["id"] == receipt["id"]), None)
            if not row or row["kind"] != "important" or row["author"] == uid:
                connection.send_error(msg["id"], "invalid", "Kan ikke kvittere for opslaget.")
                return
            seen = set(row.get("seen", []))
            if receipt["seen"]:
                seen.add(uid)
            else:
                seen.discard(uid)
            updated[rows.index(row)] = dict(row, seen=sorted(seen))
        elif "delete" in msg or "vote" in msg:
            vote = msg.get("vote", {})
            target = msg.get("delete", vote.get("id"))
            row = next((r for r in rows if r["id"] == target), None)
            if row is None:
                connection.send_error(msg["id"], "missing", "Opslaget findes ikke længere.")
                return
            if "delete" in msg:
                if row["author"] != uid and "family" not in grants(hass, connection.user):
                    connection.send_error(msg["id"], "unauthorized", "Du kan kun slette egne opslag.")
                    return
                updated.remove(row)
            elif 0 <= vote["choice"] < len(row["options"]):
                updated[rows.index(row)] = dict(row, votes={**row["votes"], uid: vote["choice"]})
            else:
                connection.send_error(msg["id"], "invalid", "Ukendt svar.")
                return
        if updated != rows:
            await store.async_save(updated)
            rows[:] = updated
            if "post" in msg and "homemate_inbox" in hass.data:
                from . import notify
                hass.async_create_task(notify.family_update(
                    hass, "Familietavlen", uid, board=True, post_id=rows[0]["id"],
                    important=rows[0]["kind"] == "important"))
        if uid not in members or not connection.user.is_active or connection.user.system_generated:
            connection.send_error(msg["id"], "unauthorized", "En aktiv familieprofil er nødvendig.")
            return
        connection.send_result(msg["id"], [
            {**{k: row[k] for k in ("id", "kind", "created", "name", "text", "options")},
             "can_delete": row["author"] == uid or "family" in grants(hass, connection.user),
             "mine": row["votes"].get(uid),
             **({"own": row["author"] == uid, "confirmed": uid in row.get("seen", []),
                 "confirmations": len(set(row.get("seen", [])) & members.keys())}
                if row["kind"] == "important" else {}),
             "counts": [list(row["votes"].values()).count(i) for i in range(len(row["options"]))]}
            for row in rows
        ])


PETS = "homemate_pets"


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/pet",
    vol.Optional("account"): str,
    vol.Optional("pet"): {
        vol.Required("name"): vol.All(str, vol.Length(max=24)),
        vol.Required("animal"): vol.All(str, vol.Length(min=1, max=50)),
        vol.Optional("symbol"): vol.All(str, vol.Length(max=16)),
        **{vol.Optional(k): vol.All(int, vol.Range(min=0, max=n))
           for k, n in (("hat", 3), ("color", 6), ("voice", 3), ("avatar", 4))},
    },
})
@websocket_api.async_response
async def pet(hass, connection, msg):
    _, members, lock = hass.data[KEY]
    store, pets = hass.data[PETS]
    user = connection.user
    uid = msg.get("account", user.id)
    async with lock:
        if not user.is_active or ("account" in msg and (
                "family" not in grants(hass, user) or "pet" not in msg or uid not in members or
                not any(a.id == uid and a.is_active and not a.system_generated
                        for a in await hass.auth.async_get_users()))):
            connection.send_error(msg["id"], "unauthorized", "Kontrollér familieprofilen.")
            return
        if "pet" in msg:
            value = msg["pet"]
            if "account" in msg:
                value = {**pets.get(uid, {}), "name": value["name"],
                         "animal": value["animal"], "symbol": ""}
            await store.async_save({**pets, uid: value})
            pets[uid] = value
        connection.send_result(msg["id"], None if "account" in msg else pets.get(uid))


PLAY = "homemate_play"


def play_day():
    from homeassistant.util import dt
    return dt.now().date().isoformat()


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/play",
    vol.Optional("action"): vol.In(["cuddle", "pairs", "treat"]),
    vol.Optional("badge"): vol.All(int, vol.Range(min=0, max=3)),
})
@websocket_api.async_response
async def playtime(hass, connection, msg):
    """Cosmetic rewards belong to the account, independent of all optional modules."""
    uid = connection.user.id
    store, players = hass.data[PLAY]
    async with hass.data[KEY][2]:
        day = play_day()
        previous = players.get(uid, {})
        state = {"day": day, "hearts": 0, "badge": 0, "done": [], **previous}
        if state["day"] != day:
            state.update(day=day, done=[])
        action = msg.get("action")
        if action and action not in state["done"]:
            state["done"] = [*state["done"], action]
            state["hearts"] += 1
        if "badge" in msg:
            if state["hearts"] < (0, 1, 3, 7)[msg["badge"]]:
                connection.send_error(msg["id"], "locked", "Optjen flere hjerter først.")
                return
            state["badge"] = msg["badge"]
        if state != previous and (action or "badge" in msg):
            await store.async_save({**players, uid: state})
            players[uid] = state
        connection.send_result(msg["id"], state)
