"""Loopback API contracts. Requires the same HA environment as tests/check.sh."""
import asyncio
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.homemate import media

film = {"id": 42, "title": "Testfilm", "releaseDate": "2026-03-02", "mediaType": "movie"}


async def service(req):
    path = req.path
    if path == "/api/current":
        ws = web.WebSocketResponse()
        await ws.prepare(req)
        for method, result in (("auth.login_with_api_key", True), ("pool.query", [{"status": "ONLINE"}])):
            msg = await ws.receive_json()
            assert msg["method"] == method
            await ws.send_json({"id": msg["id"], "jsonrpc": "2.0", "result": result})
        await ws.close()
        return ws
    if path == "/api/v2/auth/login":
        assert (await req.post())["password"] == "secret"
        result = web.Response(text="Ok.")
        result.set_cookie("SID", "test")
        return result
    if path.startswith("/api/v2/"):
        assert req.cookies["SID"] == "test"
        return web.json_response([] if "torrents" in path else {"dl_info_speed": 1000, "up_info_speed": 2})
    if path == "/transmission/rpc":
        if not req.headers.get("X-Transmission-Session-Id"):
            return web.Response(status=409, headers={"X-Transmission-Session-Id": "test"})
        return web.json_response({"arguments": {"activeTorrentCount": 1, "downloadSpeed": 50, "uploadSpeed": 20}})
    if path == "/json":
        if (await req.json())["method"] == "auth.login":
            result = web.json_response({"result": True})
            result.set_cookie("_session_id", "test")
            return result
        assert req.cookies["_session_id"] == "test"
        return web.json_response({"result": {"torrents": {}, "stats": {"download_rate": 0, "upload_rate": 0}}})
    if path == "/api/v1/search":
        assert req.headers["X-Api-Key"] == "secret" and req.query["query"] == "A & B"
        return web.json_response({"results": [film, {"mediaType": "tv"}]})
    if path == "/api/v1/request":
        assert await req.json() == {"mediaType": "movie", "mediaId": 42}
        req.app["requests"].append(42)
        return web.json_response({"status": 1}, status=201)
    if path == "/api/v1/movie/42":
        return web.json_response({**film, "mediaInfo": {"status": 2 if req.app["requests"] else 1}})
    if path == "/moved":
        raise web.HTTPFound("/api/v1/status")
    return web.json_response({
        "/api/v1/status": {"version": "2"},
        "/library/sections": {"MediaContainer": {"Directory": [{}]}},
        "/api/v3/queue": {"totalRecords": 4}, "/api/v1/queue": {"totalRecords": 2},
        "/api/v1/indexer": [{"enable": True}], "/Sessions": [{"NowPlayingItem": {"Id": "a"}}],
        "/api/v2.0/pool": [{"status": "ONLINE", "free": 2**30}],
        "/graphql": {"data": {"array": {"state": "STARTED", "capacity": {"kilobytes": {"free": 5, "total": 10}}}}},
        "/api": {"queue": {"noofslots": 2, "speed": "1 MB/s", "timeleft": "00:12"}},
    }[path])


async def denied(work):
    try:
        await work
    except media.MediaError:
        return
    raise AssertionError("Action should have been rejected")


async def test():
    app = web.Application()
    app["requests"] = []
    app.router.add_route("*", "/{path:.*}", service)
    async with TestServer(app) as server, aiohttp.ClientSession() as session:
        url = str(server.make_url("/"))
        admin = SimpleNamespace(is_admin=True, id="a")
        member = SimpleNamespace(is_admin=False, id="b")
        hass = SimpleNamespace(data={media.KEY: (AsyncMock(), {}, asyncio.Lock()),
                                     "homemate_family": (None, {"b": "Liv"}, None)})

        async def run(action, user=admin, **opts):
            msg = media.media._ws_schema({"id": 1, "action": action, "type": "homemate/media", **opts})
            return await media.handle(hass, user, msg)

        with patch.object(media, "async_get_clientsession", return_value=session):
            await denied(run("settings", member))
            await denied(run("connections", member))
            await denied(run("save", member, service="plex", url=url, key="x"))
            for name in media.SERVICES:
                configs = await run("save", service=name, url=url, key="secret", username="test")
                assert "secret" not in repr(configs)
            await denied(run("save", service="plex", url=url+"elsewhere"))
            await denied(run("save", service="plex", url=url+"?key=x", key="test"))
            await denied(media.api(session, "plex", {"url": url.rstrip("/"), "key":"x"}, "/moved"))
            checks = await run("connections")
            for name, result in checks.items():
                print(name, result)
                assert result.startswith(("Tilsluttet", "STARTED")) or result[0].isdigit(), result
            await denied(run("search", member, query="A & B"))
            await run("save", service="seerr", url=url, share=True)
            result = await run("search", member, query="A & B")
            assert len(result)==1 and result[0]["canRequest"]
            await asyncio.gather(*(run("request", member, movie=42) for _ in range(2)))
            assert app["requests"] == [42]
            assert not (await run("movie", member, movie=42))["canRequest"]
            assert await run("recent", member) and not await run("recent")
            await run("remove", service="seerr")
            await denied(run("request", member, movie=42))
            print("API, adgang og dubletkontrol OK")


asyncio.run(test())
