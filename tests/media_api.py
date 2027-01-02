"""Loopback API contracts. Requires the same HA environment as tests/check.sh."""
import asyncio
import json
from inspect import unwrap
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import aiohttp
from aiohttp import web
from aiohttp.test_utils import TestServer

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.homemate import family, media, notify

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
    if path == "/api2/json/cluster/resources":
        assert req.headers["Authorization"] == "PVEAPIToken=secret"
        return web.json_response({"data":[{"type":"node","status":"online"},{"type":"lxc","status":"running"}]})
    if path == "/api/endpoints":
        return web.json_response([{"Status":1,"Snapshots":[{"RunningContainerCount":4}]}])
    if path in ("/api/movies/wanted", "/api/episodes/wanted"):
        return web.json_response({"total":4})
    if path == "/api/v1/tv/42":
        return web.json_response({"id":42,"name":"Testserie","seasons":[{"seasonNumber":1},{"seasonNumber":2}],
            "mediaInfo":{"status":4,"seasons":[{"seasonNumber":1,"status":5},
                {"seasonNumber":2,"status":2 if "tv" in req.app["requests"] else 1}]}})
    if path == "/api/v1/search":
        assert req.headers["X-Api-Key"] == "secret" and req.query["query"] == "A & B"
        return web.json_response({"results": [film, {"mediaType": "tv", "id":42, "name":"Testserie"}]})
    if path == "/api/v1/request":
        body = await req.json()
        if body["mediaType"] == "tv":
            assert body == {"mediaType":"tv","mediaId":42,"seasons":[2]}
            req.app["requests"].append("tv")
        else:
            assert body == {"mediaType": "movie", "mediaId": 42}
            req.app["requests"].append(42)
        return web.json_response({"status": 1}, status=201)
    if path == "/api/v1/movie/42":
        return web.json_response({**film, "mediaInfo": {"status": 5 if "ready" in req.app["requests"] else 2 if req.app["requests"] else 1}})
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
        admin = SimpleNamespace(is_admin=True, is_owner=True, id="a")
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
            assert all(v["ok"] for v in (await run("health")).values())
            await denied(run("health",member))
            await run("nominate",member,movie=42)
            assert (await run("vote",member,movie=42))[0]["mine"]
            assert (await run("poll")) == [{"id":42,"title":"Testfilm","count":1,"mine":False}]
            assert (await run("vote",member,movie=42))[0]["count"] == 0
            await denied(run("reset_poll",member))
            assert not await run("reset_poll")
            result = await run("search", member, query="A & B")
            assert len(result)==1 and result[0]["canRequest"]
            await asyncio.gather(*(run("request", member, movie=42) for _ in range(2)))
            assert app["requests"] == [42]
            assert not (await run("movie", member, movie=42))["canRequest"]
            assert await run("recent", member) and not await run("recent")
            assert (await run("search",member,kind="tv",query="A & B"))[0]["title"]=="Testserie"
            await denied(run("request",member,kind="tv",movie=42))
            await denied(run("request",member,kind="tv",movie=42,season=8))
            await run("request",member,kind="tv",movie=42,season=1)
            await run("request",member,kind="tv",movie=42,season=2)
            assert app["requests"] == [42,"tv"] and len(await run("recent",member))==2
            for u in (member,admin):
                u.system_generated=False
                u.is_active=True
            hass.auth=SimpleNamespace(async_get_users=AsyncMock(return_value=[member,admin]))
            hass.services=SimpleNamespace(async_services=lambda: {"notify":{"mobile_app_demo":{}}},
                                          async_call=AsyncMock())
            hass.data["homemate_record"]=True
            box=notify.Inbox(hass,AsyncMock(),{"a":{"servers":True,"phone":"mobile_app_demo","start":0,"end":0}})
            hass.data[notify.KEY]=box
            assert notify.quiet({},23) and notify.quiet({},6) and not notify.quiet({},12)
            app["requests"].append("ready")
            async def fail_one(session,name,config):
                return name!="plex","status"
            with patch.object(notify,"async_get_clientsession",return_value=session):
                with patch.object(media,"health",side_effect=fail_one):
                    await box.check()
                    await box.check()
                assert len(box.data["a"]["items"])==1 and box.data["a"]["items"][0]["urgent"]
                assert len(box.data["b"]["items"])==1 and "Tilgængelig" in box.data["b"]["items"][0]["text"]
                assert (await run("recent",member))[1]["status"]=="Tilgængelig"
                await box.check()
                assert len(box.data["a"]["items"])==2 and not box.data["a"]["items"][0]["urgent"]
                assert hass.services.async_call.await_count==2
                assert "Testfilm" not in repr(hass.services.async_call.await_args_list)
            results=[]
            conn=SimpleNamespace(user=member,send_result=lambda _,value:results.append(value))
            for action in ("list","read","clear"):
                await unwrap(notify.inbox)(hass,conn,{"action":action,"id":1})
            assert not results[0]["items"][0]["read"] and results[1]["items"][0]["read"]
            assert not results[2]["items"] and "phones" not in results[2]
            assert len(box.data["a"]["items"])==2
            await unwrap(notify.inbox)(hass,conn,{"action":"settings","id":1,"board":True})
            await notify.family_update(hass,"Skjult tekst","b",board=True)
            assert not box.data["b"]["items"]
            members=hass.data[family.KEY][1]
            members["a"]="Bo"
            hass.data[family.KEY]=(None,members,asyncio.Lock())
            hass.data[family.BOARD]=(AsyncMock(),[])
            deliveries=[]
            hass.async_create_task=lambda coro: deliveries.append(asyncio.create_task(coro))
            author=SimpleNamespace(user=admin,send_result=lambda *_:None)
            await unwrap(family.board)(hass,author,{"id":2,"post":{"kind":"important","text":"Skjult tekst"}})
            assert len(deliveries)==1
            await deliveries[0]
            assert "Skjult tekst" in hass.data[family.BOARD][1][0]["text"]
            alert = box.data["b"]["items"][0]
            assert alert["urgent"] and alert["post_id"]==hass.data[family.BOARD][1][0]["id"]
            assert "seen" not in hass.data[family.BOARD][1][0]
            del members["a"]
            assert len(box.data["b"]["items"])==1 and "Skjult tekst" not in repr(box.data["b"]["items"])
            assert hass.services.async_call.await_count==2
            notify.add(box.data["b"],"movies","Privat")
            async def message(action, **args):
                await unwrap(notify.inbox)(hass,conn,{"action":action,"id":1,**args})
                return results[-1]
            personal, shared = [item["id"] for item in box.data["b"]["items"]]
            assert await message("count")=={"count":2}
            assert "until" not in (await message("snooze",scope="family",item=personal))["items"][0]
            assert all("until" not in r for r in (await message("snooze"))["items"])
            assert all("until" not in r for r in (await message("snooze",item=box.data["a"]["items"][0]["id"]))["items"])
            for minutes in (15, 180):
                data=await message("snooze",item=shared,minutes=minutes)
                assert minutes*60-1 < data["items"][1]["until"]-data["now"] <= minutes*60
                await message("resume",item=shared)
            before=notify.dt_util.utcnow()
            data=await message("snooze",item=shared)
            assert 3599 < data["items"][1]["until"]-data["now"] <= 3600
            assert await message("count")=={"count":1}
            await message("read",scope="family")
            assert not results[-1]["items"][1]["read"]
            await message("read",shown=[shared])
            assert not any(row["read"] for row in results[-1]["items"])
            old=members.pop("b")
            assert (await message("resume",item=shared))["items"]==[]
            assert await message("count")=={"count":0}
            members["b"]=old
            with patch.object(notify.dt_util,"utcnow",return_value=before+notify.timedelta(hours=1,seconds=1)):
                assert await message("count")=={"count":2}
            assert "until" not in (await message("resume",item=shared))["items"][1]
            assert await message("count")=={"count":2}
            assert hass.services.async_call.await_count==2
            await unwrap(notify.inbox)(hass,conn,{"action":"read","scope":"family","id":1})
            assert [r["read"] for r in results[-1]["items"]]==[False,True]
            assert len((await message("clear",shown=[personal]))["items"])==2
            old=members.pop("b")
            await unwrap(notify.inbox)(hass,conn,{"action":"clear","id":1})
            assert not results[-1]["items"] and len(box.data["b"]["items"])==2
            members["b"]=old
            await unwrap(notify.inbox)(hass,conn,{"action":"clear","scope":"family","id":1})
            assert [r["text"] for r in results[-1]["items"]]==["Privat"]
            await unwrap(notify.inbox)(hass,conn,{"action":"read","scope":"personal","id":1})
            await unwrap(notify.inbox)(hass,conn,{"action":"clear","id":1})
            assert not results[-1]["items"] and len(box.data["a"]["items"])==2
            for index in range(100):
                notify.add(box.data["b"], "movies", f"Besked {index}")
            full = await message("list")
            full.pop("now")
            counter = await message("count")
            assert counter == {"count": 100} and len(full["items"]) == 100
            sizes = [len(json.dumps(r, separators=(",", ":"), ensure_ascii=False).encode())
                     for r in (full, counter)]
            print("100 beskeder, JSON i byte (liste, antal)", sizes)
            await message("read")
            await message("clear")
            hass.data["postmate"]={"mate":SimpleNamespace(brief=lambda uid:["Privat opgave"],
                book=SimpleNamespace(settings={"tasks":True}))}
            box.data["b"]["tasks"]=0
            with patch.object(notify,"async_get_clientsession",return_value=session):
                await box.check()
                await box.check()
            reminders=box.data["b"]["items"]
            assert len(reminders)==1 and reminders[0]["target"]=="taskmate"
            assert "Privat opgave" not in repr(reminders)
            await run("remove", service="seerr")
            await denied(run("request", member, movie=42))
            print("API, adgang og dubletkontrol OK")


asyncio.run(test())
