"""Private inbox and optional background monitoring for HomeMate."""
import asyncio
from copy import deepcopy
from datetime import timedelta
import logging
from uuid import uuid4

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.storage import Store
from homeassistant.util import dt as dt_util

from .family import grants, KEY as FAMILY
from . import media

KEY = "homemate_inbox"
_LOGGER = logging.getLogger(__name__)


def can_see_media(hass, user, config):
    return bool(config and (("servers" in grants(hass, user)) or (
        config.get("share") and user.id in hass.data["homemate_family"][1])))


def visible(hass, user, profile):
    config = hass.data[media.KEY][1].get("seerr")
    access = can_see_media(hass, user, config)
    allowed = set()
    if user.id in hass.data.get(FAMILY, (None, {}))[1]:
        allowed.update(("discover", "board"))
    if "servers" in grants(hass, user):
        allowed.add("servers")
    if access:
        allowed.add("movies")
    if hass.data.get("postmate", {}).get("mate"):
        allowed.update(("taskmate", "rewardmate"))
    return [r for r in profile.get("items", []) if r["target"] in allowed]


def quiet(options, hour):
    start, end = options.get("start", 22), options.get("end", 7)
    return start <= hour < end if start <= end else hour >= start or hour < end


def add(profile, target, text, urgent=False):
    row = {"id": uuid4().hex, "time": dt_util.utcnow().isoformat(), "target": target,
           "text": text, "urgent": urgent, "read": False}
    profile["items"] = [row, *profile.get("items", [])][:100]


def phones(hass):
    return sorted(k for k in hass.services.async_services().get("notify", {})
                  if k.startswith("mobile_app_"))


class Inbox:
    def __init__(self, hass, store, data):
        self.hass = hass
        self.store = store
        self.data = data
        self.lock = asyncio.Lock()
        self.running = False

    async def save(self, data):
        await self.store.async_save(data)
        self.data = data

    async def deliver(self, post, row, kind):
        """Keep task names, pictures and private shop items out of messages."""
        async with self.lock:
            users = await self.hass.auth.async_get_users()
            if self.hass.data.get("postmate", {}).get("mate") is not post:
                return
            data = dict(self.data)
            for user in users:
                if not user.is_active or user.system_generated:
                    continue
                person = post.person(user.id)
                if not person or not data.get(user.id, {}).get("rewards", True):
                    continue
                target = "taskmate"
                if kind == "pending":
                    if not post.book.may_approve(row, person):
                        continue
                    if not row["owner"] and "tasks" not in grants(self.hass, user):
                        continue
                    text = "En opgave venter på din godkendelse."
                elif person != row["who"]:
                    continue
                elif kind == "purchase":
                    target = "rewardmate"
                    text = f"Køb registreret · {-row['stars']} point"
                elif kind == "rejected":
                    text = "Opgaven blev afvist. Du kan sende den igen."
                else:
                    text = "Opgaven blev godkendt." if kind == "approved" else "Belønning optjent."
                    if kind == "earned":
                        target = "rewardmate"
                    if row["xp"] or row["stars"]:
                        text += f" {row['xp']} XP · {row['stars']} point"
                profile = deepcopy(data.get(user.id, {}))
                add(profile, target, text)
                data[user.id] = profile
            if data != self.data:
                await self.save(data)

    async def check(self, now=None):
        if self.running or "homemate_record" not in self.hass.data:
            return
        self.running = True
        try:
            async with asyncio.timeout(240):
                await self.poll()
        except TimeoutError:
            _LOGGER.warning("NotifyMate nåede ikke alle tjenester inden for tidsgrænsen")
        finally:
            self.running = False

    async def poll(self):
        hass = self.hass
        media_store, services, media_lock = hass.data[media.KEY]
        config = services.get("seerr")
        users = {u.id: u for u in await hass.auth.async_get_users()
                 if u.is_active and not u.system_generated}
        monitored = [u for u in users.values() if ("servers" in grants(hass, u)) and
                     self.data.get(u.id, {}).get("servers")]
        recent = config.get("recent", {}) if config else {}
        requests = {media.identity(item) for uid, items in recent.items()
                    if uid in users and can_see_media(hass, users[uid], config)
                    and self.data.get(uid, {}).get("movies", True)
                    for item in items if item["status"] not in ("Tilgængelig", "Afvist", "Mislykket")}
        now = dt_util.now()
        today = now.date().isoformat()
        post = hass.data.get("postmate", {}).get("mate")
        reminders = [uid for uid, p in self.data.items() if post and uid in users
                     and 0 <= p.get("tasks", -1) <= now.hour and p.get("last") != today]
        if not requests and not monitored and not reminders:
            return
        session = async_get_clientsession(hass)
        limit = asyncio.Semaphore(4)

        async def lookup(identity):
            async with limit:
                try:
                    return await media.details(session, config, *identity)
                except (media.MediaError, KeyError, ValueError, TypeError, AttributeError):
                    return None

        async def probe(name, conn):
            async with limit:
                ok, _ = await media.health(session, name, conn)
                return name, conn, ok

        checks = list(services.items()) if monitored else []
        results, health = await asyncio.gather(
            asyncio.gather(*(lookup(i) for i in requests)),
            asyncio.gather(*(probe(n, c) for n, c in checks)))
        latest = {media.identity(item): item for item in results if item}
        outgoing = []
        async with media_lock, self.lock:
            if "homemate_record" not in hass.data:
                return
            updated = deepcopy(self.data)
            film_changes = {}
            if post and post is hass.data.get("postmate", {}).get("mate") and post.book.settings["tasks"]:
                for uid in reminders:
                    profile = updated[uid]
                    if not 0 <= profile.get("tasks", -1) <= now.hour:
                        continue
                    count = len(post.brief(uid) or [])
                    if count:
                        add(profile,"taskmate",f"TaskMate · {count} opgave" + ("r" if count != 1 else "") + " med frist i dag eller tidligere")
                        profile["last"] = today
            if config and services.get("seerr") is config:
                for uid, items in config["recent"].items():
                    if uid not in users or not can_see_media(hass, users[uid], config):
                        continue
                    profile = updated.setdefault(uid, {})
                    if not profile.get("movies", True):
                        continue
                    for old in items:
                        new = latest.get(media.identity(old))
                        if not new or old["status"] == new["status"]:
                            continue
                        # Seerr can briefly return an unknown state just after submission.
                        if new["status"] == "Ukendt":
                            continue
                        label = new["title"]
                        if new.get("season"):
                            label += f" · Sæson {new['season']}"
                        add(profile, "movies", label+" · "+new["status"])
                        film_changes.setdefault(uid, {})[media.identity(old)] = new
            for user in monitored:
                profile = updated[user.id]
                if not profile.get("servers"):
                    continue
                previous = profile.setdefault("health", {})
                for name, conn, ok in health:
                    if services.get(name) is not conn:
                        continue
                    if previous.get(name, True) != ok:
                        add(profile, "servers", name+" · "+(
                            "Forbindelsen virker igen" if ok else "Kan ikke hente status"), not ok)
                    previous[name] = ok
                profile["health"] = {n: v for n, v in previous.items() if n in services}
            if updated != self.data:
                for uid, profile in updated.items():
                    items = profile.get("items", [])
                    old = self.data.get(uid, {}).get("items", [])
                    if (items and items[:1] != old[:1] and uid in users and ("servers" in grants(hass, users[uid]))
                            and profile.get("phone") in phones(hass)
                            and not quiet(profile, dt_util.now().hour)):
                        outgoing.append(profile["phone"])
                await self.save(updated)
            if film_changes:
                history = {uid: [film_changes.get(uid, {}).get(media.identity(r), r) for r in items]
                           for uid, items in config["recent"].items()}
                await media_store.async_save({**services, "seerr": {**config, "recent": history}})
                config["recent"] = history
        for phone in set(outgoing):
            try:
                await hass.services.async_call("notify", phone, {
                    "title": "HomeMate", "message": "Du har nyt i NotifyMate."}, blocking=True)
            except Exception:
                _LOGGER.warning("NotifyMate kunne ikke levere en mobilbesked")


async def family_update(hass, topic, author, *, board=False, post_id=None, important=False):
    """Send only generic updates to opted-in active profiles. Coalesce pushes."""
    box = hass.data[KEY]
    outgoing = set()
    now = dt_util.utcnow()
    async with box.lock:
        data = dict(box.data)
        for user in await hass.auth.async_get_users():
            uid = user.id
            if (not user.is_active or user.system_generated or uid == author
                    or uid not in hass.data[FAMILY][1] or not data.get(uid, {}).get("board" if board else "club")):
                continue
            profile = deepcopy(data[uid])
            if board:
                text = "Vigtigt opslag · kvittér på familietavlen." if important else "Nyt indlæg på familietavlen."
                add(profile, "board", text, urgent=important)
                if post_id:
                    profile["items"][0]["post_id"] = post_id
                data[uid] = profile
                continue
            add(profile, "discover", f"{topic} · Nyt fra familien.")
            phone = profile.get("phone")
            if ("servers" in grants(hass, user) and phone in phones(hass)
                    and not quiet(profile, dt_util.now().hour)
                    and now.timestamp() - profile.get("club_sent", 0) >= 60):
                outgoing.add(phone)
                profile["club_sent"] = now.timestamp()
            data[uid] = profile
        if data != box.data:
            await box.save(data)
    for phone in outgoing:
        try:
            await hass.services.async_call("notify", phone, {
                "title": "HomeMate", "message": "Du har nyt fra familien."}, blocking=True)
        except Exception:
            _LOGGER.warning("Kunne ikke sende familiebesked")


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = Inbox(hass, store, await store.async_load() or {})
    websocket_api.async_register_command(hass, inbox)


def start(hass, entry):
    def deliver(post, row, kind):
        entry.async_create_background_task(
            hass, hass.data[KEY].deliver(post, row, kind), "HomeMate indbakke")

    hass.data["homemate_deliver"] = deliver
    def remove_delivery():
        hass.data.pop("homemate_deliver", None)

    entry.async_on_unload(remove_delivery)
    entry.async_on_unload(async_track_time_interval(
        hass, hass.data[KEY].check, timedelta(minutes=5)))


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/inbox",
    vol.Optional("action", default="list"): vol.In(["list", "count", "read", "clear", "settings", "check", "snooze", "resume"]),
    vol.Optional("item"): str,
    vol.Optional("minutes"): vol.In([15, 60, 180]),
    vol.Optional("shown"): vol.All(list, vol.Length(max=100), [str]),
    vol.Optional("movies"): bool,
    vol.Optional("rewards"): bool,
    vol.Optional("tasks"): vol.All(int, vol.Range(min=-1, max=23)),
    vol.Optional("servers"): bool,
    vol.Optional("club"): bool,
    vol.Optional("board"): bool,
    vol.Optional("scope"): vol.In(["all", "family", "personal"]),
    vol.Optional("phone"): str,
    vol.Optional("start"): vol.All(int, vol.Range(min=0, max=23)),
    vol.Optional("end"): vol.All(int, vol.Range(min=0, max=23)),
})
@websocket_api.async_response
async def inbox(hass, connection, msg):
    box, user = hass.data[KEY], connection.user
    action = msg.get("action", "list")
    if not user.is_active or user.system_generated:
        connection.send_error(msg["id"], "denied", "Kræver en aktiv konto.")
        return
    if action == "check":
        if "servers" not in grants(hass, user):
            connection.send_error(msg["id"], "denied", "Kræver adgang til ServerMate.")
            return
        await box.check()
    async with box.lock:
        if not user.is_active or user.system_generated:
            connection.send_error(msg["id"], "denied", "Kræver en aktiv konto.")
            return
        original = box.data.get(user.id, {})
        now = dt_util.utcnow().timestamp()
        if action == "count":
            unread = sum(not row["read"] and row.get("until", 0) <= now
                         for row in visible(hass, user, original))
            connection.send_result(msg["id"], {"count": unread})
            return
        profile = deepcopy(original)
        if action == "settings":
            for key in ("club", "board", "movies", "start", "end", "tasks", "rewards"):
                if key in msg:
                    profile[key] = msg[key]
            if "servers" in grants(hass, user):
                profile["servers"] = msg.get("servers", False)
                profile["phone"] = msg.get("phone") if msg.get("phone") in phones(hass) else ""
        if action in ("read", "clear", "snooze", "resume"):
            scope = msg.get("scope", "all")
            shown = set(msg["shown"]) if "shown" in msg else None
            selected = set()
            for row in visible(hass, user, profile):
                category = "family" if row["target"] in ("board", "discover") else "personal"
                if scope not in ("all", category) or (shown is not None and row["id"] not in shown):
                    continue
                if "item" in msg and row["id"] != msg["item"]:
                    continue
                if (row.get("until", 0) > now) != (action == "resume"):
                    continue
                if action in ("snooze", "resume") and ("item" not in msg or row["read"]):
                    continue
                selected.add(row["id"])
                if action == "read":
                    row["read"] = True
                elif action == "snooze":
                    row["until"] = now + msg.get("minutes", 60) * 60
                elif action == "resume":
                    row.pop("until", None)
            if action == "clear":
                profile["items"] = [r for r in profile.get("items", [])
                                    if not r["read"] or r["id"] not in selected]
        if profile != original:
            await box.save({**box.data, user.id: profile})
        if not user.is_active or user.system_generated:
            connection.send_error(msg["id"], "denied", "Kræver en aktiv konto.")
            return
        result = {"now": dt_util.utcnow().timestamp(), "club": profile.get("club", False), "board": profile.get("board", False),
                  "rewards": profile.get("rewards", True),
                  "tasks": profile.get("tasks", -1), "items": visible(hass, user, profile), "movies": profile.get("movies", True),
                  "start": profile.get("start", 22), "end": profile.get("end", 7)}
        if "servers" in grants(hass, user):
            result.update(servers=profile.get("servers", False), phones=phones(hass),
                          phone=profile.get("phone", ""))
        connection.send_result(msg["id"], result)
