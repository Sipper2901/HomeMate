"""HomeMate media gateway. Only administrators can configure fixed upstreams."""
import asyncio
import json
import re
from urllib.parse import urlsplit

from aiohttp import ClientError, ClientTimeout
import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store

from .family import grants
from .servers import SERVERS, server_status

KEY = "homemate_media"
SERVICES = ("seerr", "plex", "sonarr", "radarr", "prowlarr", "lidarr") + SERVERS
PATHS = {"lidarr": "/api/v1/queue", "seerr": "/api/v1/status", "plex": "/library/sections",
         "sonarr": "/api/v3/queue", "radarr": "/api/v3/queue",
         "prowlarr": "/api/v1/indexer"}
STATES = {1: "Ukendt", 2: "Afventer godkendelse", 3: "Under behandling",
          4: "Delvist tilgængelig", 5: "Tilgængelig", 6: "Fjernet"}


class MediaError(Exception):
    """User-facing message without URL, API key or response body."""


def endpoint(raw):
    url = raw.strip().rstrip("/")
    try:
        parts = urlsplit(url)
        if (parts.scheme in ("http", "https") and parts.hostname and not parts.username
                and "@" not in parts.netloc and parts.port != 0
                and not any(c in url for c in ("?", "#", "\\"))
                and not any(c.isspace() or ord(c) < 32 for c in url)):
            return url
    except ValueError:
        pass
    raise MediaError("Brug en HTTP- eller HTTPS-baseadresse uden login eller parametre.")


async def api(session, name, config, path, *, params=None, body=None):
    if not config:
        raise MediaError("Forbindelsen mangler.")
    header = "X-Plex-Token" if name == "plex" else "X-Api-Key"
    try:
        async with session.request(
            "POST" if body else "GET", config["url"] + path,
            headers={header: config["key"], "Accept": "application/json"},
            params=params, json=body, allow_redirects=False, timeout=ClientTimeout(total=10)
        ) as response:
            if response.status in (401, 403):
                raise MediaError("Kontrollér nøgle og rettigheder.")
            if response.status == 409:
                raise MediaError("Anmodningen findes allerede. Opdatér status.")
            if not 200 <= response.status < 300:
                raise MediaError(f"Tjenesten svarede med HTTP {response.status}.")
            buf = bytearray()
            async for chunk in response.content.iter_chunked(65536):
                buf.extend(chunk)
                if len(buf) > 4000000:
                    raise MediaError("Svaret er for stort.")
            return json.loads(buf)
    except (TimeoutError, ClientError, ValueError, UnicodeError):
        raise MediaError("Intet gyldigt svar. Kontrollér forbindelsen og opdatér status.") from None


async def probe(session, name, config):
    return (await health(session, name, config))[1]


async def health(session, name, config):
    if name in SERVERS:
        return await server_status(name, config)
    try:
        data = await api(session, name, config, PATHS[name])
        if name == "plex":
            libraries = data["MediaContainer"].get("Directory", [])
            return True, f"{len(libraries)} biblioteker"
        if name == "prowlarr":
            return True, f"{sum(bool(item.get('enable')) for item in data)} aktive indeksere"
        if name in ("sonarr", "radarr", "lidarr"):
            return True, f"{int(data['totalRecords'])} i kø"
        return True, "Tilsluttet · " + str(data["version"])[:40]
    except MediaError as exc:
        return False, str(exc)
    except (KeyError, TypeError, AttributeError, ValueError):
        return False, "Uventet svar fra tjenesten."


def movie(item, kind="movie", season=None):
    info = item.get("mediaInfo") or {}
    requests = info.get("requests") or []
    status = info.get("status", 1)
    if kind == "tv" and season is not None:
        selected = next((r for r in info.get("seasons") or [] if r.get("seasonNumber") == season), {})
        status = selected.get("status", 5 if status == 5 else 1)
        requests = [r for r in requests if any(
            x.get("seasonNumber") == season for x in r.get("seasons") or [])]
    label = STATES.get(status, "Ukendt")
    if status in (1, 2, 6) and requests:
        label = {1: "Afventer godkendelse", 2: "Godkendt", 3: "Afvist",
                 4: "Mislykket"}.get(requests[-1].get("status"), label)
    seasons = [s["seasonNumber"] for s in item.get("seasons") or []
               if isinstance(s.get("seasonNumber"), int) and 0 < s["seasonNumber"] <= 1000]
    poster = item.get("posterPath") or ""
    return {"poster": poster if re.fullmatch(r"/[A-Za-z0-9_-]+[.](?:jpg|png)", poster) else "",
            "id": int(item["id"]), "title": str(item.get("title") or item.get("name") or "Uden titel")[:180],
            "kind": kind, "season": season, "seasons": seasons,
            "overview": str(item.get("overview") or "")[:450],
            "rating": round(float(item.get("voteAverage") or 0), 1),
            "year": (item.get("releaseDate") or item.get("firstAirDate") or "")[:4], "status": label,
            "canRequest": status in (1, 6) and not requests}


def identity(item):
    return item.get("kind", "movie"), item["id"], item.get("season")


async def details(session, config, kind, mid, season=None):
    raw = await api(session, "seerr", config, f"/api/v1/{kind}/{mid}", params={"language": "da"})
    item = movie(raw, kind, season)
    if item["id"] != mid:
        raise MediaError("Titlens id stemmer ikke.")
    if season is not None and season not in item["seasons"]:
        raise MediaError("Sæsonen blev ikke fundet.")
    return item


async def setup(hass):
    store = Store(hass, 1, KEY, private=True)
    hass.data[KEY] = (store, await store.async_load() or {}, asyncio.Lock())
    websocket_api.async_register_command(hass, media)


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/media",
    vol.Required("action"): vol.In(["settings", "save", "remove", "connections", "search", "movie", "request", "recent", "poll", "nominate", "vote", "reset_poll", "health"]),
    vol.Optional("service"): vol.In(SERVICES),
    vol.Optional("url"): vol.All(str, vol.Length(max=500)),
    vol.Optional("username"): vol.All(str, vol.Length(max=128)),
    vol.Optional("key"): vol.All(str, vol.Length(max=512)),
    vol.Optional("share"): bool,
    vol.Optional("query"): vol.All(str, vol.Length(max=100)),
    vol.Optional("kind", default="movie"): vol.In(["movie", "tv"]),
    vol.Optional("season"): vol.All(int, vol.Range(min=1, max=1000)),
    vol.Optional("movie"): vol.All(int, vol.Range(min=1, max=2147483647)),
})
@websocket_api.async_response
async def media(hass, connection, msg):
    try:
        result = await handle(hass, connection.user, msg)
    except MediaError as exc:
        connection.send_error(msg["id"], "media", str(exc))
    except (KeyError, ValueError, TypeError, AttributeError, IndexError):
        connection.send_error(msg["id"], "media", "Uventet svar eller manglende valg.")
    else:
        connection.send_result(msg["id"], result)


async def handle(hass, user, msg):
    store, saved, lock = hass.data[KEY]
    action = msg["action"]
    session = async_get_clientsession(hass)
    if action in ("settings", "save", "remove", "connections", "health"):
        if "servers" not in grants(hass, user):
            raise MediaError("Du mangler adgang til ServerMate.")
        if action == "health":
            configs = list(saved.items())
            readings = await asyncio.gather(*(health(session, n, c) for n, c in configs))
            return {n: {"ok": ok, "value": text}
                    for (n, _), (ok, text) in zip(configs, readings)}
        if action == "connections":
            configs = list(saved.items())
            return dict(zip([n for n, _ in configs], await asyncio.gather(
                *(probe(session, n, c) for n, c in configs))))
        async with lock:
            if action != "settings":
                name = msg["service"]
                updated = saved.copy()
                if action == "remove":
                    updated.pop(name, None)
                else:
                    old = saved.get(name, {})
                    url = endpoint(msg["url"])
                    token = msg.get("key", "").strip()
                    if not token and url == old.get("url"):
                        token = old.get("key", "")
                    if not token or not token.isprintable():
                        raise MediaError("Indtast en ny nøgle ved ny eller ændret adresse.")
                    updated[name] = {"poll": old.get("poll", {}) if url == old.get("url") else {},
                                     "url": url, "key": token, "username": msg.get("username", "").strip(),
                                     "share": name == "seerr" and msg.get("share", False),
                                     "recent": old.get("recent", {}) if url == old.get("url") else {}}
                await store.async_save(updated)
                saved.clear()
                saved.update(updated)
            return {n: {"url": c["url"], "username": c.get("username", ""), "share": c["share"]} for n, c in saved.items()}

    config = saved.get("seerr")
    family = hass.data.get("homemate_family")
    if "servers" not in grants(hass, user) and not (config and config["share"] and family and user.id in family[1]):
        raise MediaError("En administrator skal give familien adgang til Seerr.")
    if not config:
        raise MediaError("Tilføj Seerr under Forbindelser.")
    if action in ("poll", "nominate", "vote", "reset_poll"):
        if action == "reset_poll" and "servers" not in grants(hass, user):
            raise MediaError("Kun en administrator kan nulstille afstemningen.")
        candidate = None
        if action == "nominate":
            candidate = await details(session, config, "movie", int(msg["movie"]))
        async with lock:
            if config is not saved.get("seerr") or (not ("servers" in grants(hass, user)) and user.id not in family[1]):
                raise MediaError("Adgang eller forbindelse er ændret.")
            poll = config.get("poll", {})
            choices = poll.get("choices", {}).copy()
            votes = poll.get("votes", {}).copy()
            if action == "reset_poll":
                choices.clear()
                votes.clear()
            if candidate:
                mid = str(candidate["id"])
                if len(choices) >= 12 and mid not in choices:
                    raise MediaError("Der er plads til 12 film i afstemningen.")
                choices[mid] = candidate["title"]
            if action == "vote":
                mid = str(msg["movie"])
                if mid not in choices:
                    raise MediaError("Filmen findes ikke længere i afstemningen.")
                if votes.get(user.id) == mid:
                    votes.pop(user.id)
                else:
                    votes[user.id] = mid
            if action != "poll":
                new = {"choices": choices, "votes": votes}
                await store.async_save({**saved, "seerr": {**config, "poll": new}})
                config["poll"] = new
            return [{"id": int(mid), "title": title, "mine": votes.get(user.id) == mid,
                     "count": list(votes.values()).count(mid)} for mid, title in choices.items()]
    if action == "recent":
        return config["recent"].get(user.id, [])
    kind = msg.get("kind", "movie")
    if action == "search":
        query = msg["query"].strip()
        if not query:
            raise MediaError("Skriv en filmtitel.")
        data = await api(session, "seerr", config, "/api/v1/search", params={"query": query, "language": "da"})
        return [movie(r, kind) for r in data["results"] if r.get("mediaType") == kind][:20]

    mid = int(msg["movie"])
    season = msg.get("season") if kind == "tv" else None
    if action == "movie":
        return await details(session, config, kind, mid, season)
    if kind == "tv" and season is None:
        raise MediaError("Vælg en sæson.")
    async with lock:
        if saved.get("seerr") is not config:
            raise MediaError("Forbindelsen er ændret. Søg igen.")
        item = await details(session, config, kind, mid, season)
        if "servers" not in grants(hass, user) and user.id not in family[1]:
            raise MediaError("Adgang til Seerr er fjernet.")
        if not item["canRequest"]:
            return item
        reply = await api(session, "seerr", config, "/api/v1/request",
                          body={"mediaType": kind, "mediaId": mid, **({"seasons": [season]} if season else {})})
        item.update(status={1: "Afventer godkendelse", 2: "Godkendt", 3: "Afvist"}.get(
            reply.get("status"), "Sendt til Seerr"), canRequest=False)
        history = config["recent"].copy()
        history[user.id] = [item] + [r for r in history.get(user.id, []) if identity(r) != identity(item)][:19]
        config["recent"] = history
        await store.async_save(saved)
        return item
