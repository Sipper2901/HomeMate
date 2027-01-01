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
    admin = user.is_admin
    if change is not None and not admin:
        connection.send_error(msg["id"], "unauthorized", "Kun administratorer kan ændre profiler.")
        return
    async with lock:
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
