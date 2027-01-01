"""Brugerens tilladelser til nye kalenderaftaler i HomeMate."""
import asyncio
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.components.calendar.const import CalendarEntityFeature
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.storage import Store

KEY = "homemate_calendar_grants"
ENTITY = vol.All(str, vol.Match(r"^calendar\.[a-z0-9_]+$"))


def local_time(value, zone):
    """Afvis manglende eller tvetydige klokkeslæt ved skift til sommertid."""
    naive = datetime.strptime(value, "%Y-%m-%dT%H:%M")
    first = naive.replace(tzinfo=zone)
    if first.utcoffset() != first.replace(fold=1).utcoffset():
        raise ValueError("Tvetydigt tidspunkt")
    return first.astimezone(timezone.utc)


def destinations(hass, user):
    registry = er.async_get(hass)
    result = {}
    for state in hass.states.async_all("calendar"):
        entity = state.entity_id
        row = registry.async_get(entity)
        if (row is None or row.platform == "remote_calendar"
                or not user.permissions.check_entity(entity, "read")
                or not user.permissions.check_entity(entity, "control")
                or not (state.attributes.get("supported_features", 0) & CalendarEntityFeature.CREATE_EVENT)):
            continue
        result[entity] = row.id
    return result


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = (store, await store.async_load() or {}, asyncio.Lock())
    for command in (grants, create):
        websocket_api.async_register_command(hass, command)


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/calendar_permissions",
    vol.Optional("allowed"): [ENTITY],
})
@websocket_api.async_response
async def grants(hass, connection, msg):
    store, saved, lock = hass.data[KEY]
    user = connection.user
    async with lock:
        options = destinations(hass, user)
        if "allowed" in msg:
            if not set(msg["allowed"]).issubset(options):
                connection.send_error(msg["id"], "denied", "Kalenderen er ikke skrivbar.")
                return
            new = [options[key] for key in msg["allowed"]]
            await store.async_save({**saved, user.id: new})
            saved[user.id] = new
        connection.send_result(msg["id"], {
            "options": list(options),
            "allowed": [key for key, uid in options.items() if uid in saved.get(user.id, [])],
        })


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/create_appointment",
    vol.Required("calendar"): ENTITY,
    vol.Required("summary"): vol.All(str, str.strip, vol.Length(min=1, max=200)),
    vol.Required("start"): str,
    vol.Required("end"): str,
})
@websocket_api.async_response
async def create(hass, connection, msg):
    _, saved, lock = hass.data[KEY]
    user, entity = connection.user, msg["calendar"]
    async with lock:
        uid = destinations(hass, user).get(entity)
        state = hass.states.get(entity)
        if not uid or uid not in saved.get(user.id, []) or not state or state.state == "unavailable":
            connection.send_error(msg["id"], "denied", "Vælg en kalender med skriveadgang.")
            return
    try:
        zone = ZoneInfo(hass.config.time_zone)
        start, end = (local_time(msg[k], zone) for k in ("start", "end"))
        if end <= start:
            raise ValueError
    except ValueError:
        connection.send_error(msg["id"], "time", "Tjek dato, sluttid og skift til sommertid.")
        return
    try:
        await hass.services.async_call(
            "calendar", "create_event",
            {"entity_id": entity, "summary": msg["summary"],
             "start_date_time": start, "end_date_time": end},
            blocking=True, context=connection.context(msg),
        )
    except (HomeAssistantError, vol.Invalid, TimeoutError):
        connection.send_error(msg["id"], "failed", "Kontrollér kalenderen, før du prøver igen.")
        return
    connection.send_result(msg["id"], True)
