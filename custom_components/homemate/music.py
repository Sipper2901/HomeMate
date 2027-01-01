"""Account-scoped sleep timers and one-shot alarms on HA media players."""
import asyncio
from datetime import timedelta
import logging
from uuid import uuid4

import voluptuous as vol
from homeassistant.components import websocket_api as ws
from homeassistant.components.media_player import MediaPlayerEntityFeature as Feature
from homeassistant.core import Context
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt

KEY = "homemate_music"
_LOG = logging.getLogger(__name__)
COMMANDS = {"pause": ("media_pause", Feature.PAUSE), "stop": ("media_stop", Feature.STOP),
            "wake": ("media_play", Feature.PLAY)}


def permitted(hass, user, entity, action):
    if not user or not user.is_active or user.system_generated or not entity.startswith("media_player."):
        return False
    if not all(user.permissions.check_entity(entity, access) for access in ("read", "control")):
        return False
    state = hass.states.get(entity)
    return bool(state and state.state not in ("unknown", "unavailable") and
                state.attributes.get("supported_features", 0) & COMMANDS[action][1])


class Timers:
    def __init__(self, hass, store, rows):
        self.hass = hass
        self.store = store
        self.rows = rows
        self.lock = asyncio.Lock()

    async def save(self, rows):
        await self.store.async_save(rows)
        self.rows = rows

    async def tick(self, now):
        stamp = now.timestamp()
        if not any(r["at"] <= stamp for r in self.rows):
            return
        async with self.lock:
            due = [r for r in self.rows if r["at"] <= stamp]
            if not due:
                return
            await self.save([r for r in self.rows if r["at"] > stamp])
        for r in due:
            if stamp - r["at"] >= 60:
                continue
            user = await self.hass.auth.async_get_user(r["user"])
            entity, action = r["entity"], r["action"]
            if not permitted(self.hass, user, entity, action):
                continue
            try:
                await self.hass.services.async_call(
                    "media_player", COMMANDS[action][0], {"entity_id": entity},
                    blocking=True, context=Context(user_id=user.id))
            except Exception:
                _LOG.warning("MusicMate kunne ikke udføre timer på %s", entity)


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = Timers(hass, store, await store.async_load() or [])
    ws.async_register_command(hass, timers)


def start(hass, entry):
    entry.async_on_unload(async_track_time_interval(hass, hass.data[KEY].tick, timedelta(seconds=10)))


@ws.websocket_command({
    vol.Required("type"): "homemate/music_timer",
    vol.Optional("cancel"): str,
    vol.Optional("schedule"): {
        vol.Required("entity"): cv.entity_id,
        vol.Required("action"): vol.In(list(COMMANDS)),
        vol.Required("at"): vol.All(int, vol.Range(min=1)),
    },
})
@ws.async_response
async def timers(hass, connection, msg):
    user = connection.user
    engine = hass.data[KEY]
    async with engine.lock:
        rows = engine.rows
        if plan := msg.get("schedule"):
            if not permitted(hass, user, plan["entity"], plan["action"]):
                connection.send_error(msg["id"], "denied", "Afspilleren er utilgængelig eller mangler adgang.")
                return
            if not 0 < plan["at"] - dt.utcnow().timestamp() <= 26 * 3600:
                connection.send_error(msg["id"], "invalid", "Vælg en tid inden for 26 timer.")
                return
            rows = [r for r in rows if not (r["user"] == user.id and r["entity"] == plan["entity"]
                    and (r["action"] == "wake") == (plan["action"] == "wake"))]
            await engine.save([*rows, dict(plan, id=uuid4().hex, user=user.id)])
        elif "cancel" in msg:
            await engine.save([r for r in rows if r["user"] != user.id or r["id"] != msg["cancel"]])
        connection.send_result(msg["id"], [
            {k: v for k, v in r.items() if k != "user"} for r in engine.rows
            if r["user"] == user.id and user.permissions.check_entity(r["entity"], "read")
        ])
