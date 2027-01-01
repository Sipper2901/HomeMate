"""Family membership is administered per active Home Assistant account."""
import asyncio

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.helpers.storage import Store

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
            post = hass.data.get("postmate", {}).get("mate")
            if post:
                post.tell()
        connection.send_result(msg["id"], {"labels": AREAS, "accounts": [
            {"id": u.id, "name": u.name or "Uden navn", "areas": grants(hass, u),
             "owner": u.is_owner} for u in users]})
