"""Exercise HomeMate's account key through three local HA WebSocket clients."""
import asyncio
from contextlib import AsyncExitStack
from pathlib import Path
import tempfile
import sys

from aiohttp import ClientSession
from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant
from homeassistant.components.frontend.storage import async_user_store

from homeassistant.components import websocket_api
from homeassistant.helpers.storage import Store

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.homemate import club, notify

KEY = "homemate_app_choices_v1"
assert KEY in (Path(__file__).resolve().parents[1] / "custom_components/homemate/frontend/panel.js").read_text()


async def clients(hass):
    async with AsyncExitStack() as stack:
        # Own the listener before creating tokens. An occupied port aborts the test.
        server = getattr(hass.http, "_server", None)
        addresses = [s.getsockname() for s in server.sockets] if server else hass.http.runner.addresses
        if ("127.0.0.1", 8124) not in addresses:
            raise RuntimeError("HA-testserver mangler")
        session = await stack.enter_async_context(ClientSession())

        async def connect(user):
            refresh = await hass.auth.async_create_refresh_token(user, client_id="http://127.0.0.1:8124/")
            ws = await stack.enter_async_context(session.ws_connect("http://127.0.0.1:8124/api/websocket"))
            assert (await ws.receive_json())["type"] == "auth_required"
            await ws.send_json({"type":"auth", "access_token":hass.auth.async_create_access_token(refresh)})
            assert (await ws.receive_json())["type"] == "auth_ok"
            seq = 0

            async def call(value=None, *, action=None, meal=None, ride=None, denied=False, **args):
                nonlocal seq
                seq += 1
                request = {"type":"frontend/get_user_data","key":KEY,"id":seq}
                if value is not None:
                    request.update(type="frontend/set_user_data", value=value)
                if action:
                    request = {"type":"homemate/inbox", "action":action, "id":seq, **args}
                if meal is not None:
                    request = {"type":"homemate/club", "view":"meal", "payload":{"day":meal}, "id":seq, **args}
                if ride is not None:
                    request = {"type":"homemate/club", "view":"rides", "payload":ride, "id":seq, **args}
                await ws.send_json(request)
                response = await ws.receive_json()
                if denied:
                    assert response["id"] == seq and not response["success"] and response["error"]["code"]=="denied"
                    return
                if ride is not None and not response["success"]:
                    assert response["id"] == seq and response["error"]["code"]=="invalid"
                    return "invalid"
                assert response["success"] and response["id"] == seq, response.get("error")
                if action or meal is not None or ride is not None:
                    return response["result"]
                if value is None:
                    return response["result"]["value"]
            return call

        first = await hass.auth.async_create_user("Test A")
        second = await hass.auth.async_create_user("Test B")
        phone, tablet, other = await connect(first), await connect(first), await connect(second)
        a = {"music":False, "wallmate":True}
        b = {"music":True, "wallmate":False}
        assert await tablet() is None
        await phone(a)
        assert await tablet() == a and await other() is None
        await other(b)
        assert await phone() == a and await tablet() == a and await other() == b
        await tablet({"music":False})
        assert await phone() == {"music":False} and await other() == b
        assert (await async_user_store(hass, first.id)).data[KEY] == {"music":False}
        print("Appvalg · to klienter på samme konto og adskilt anden konto OK")

        websocket_api.async_register_command(hass, club.club)
        profiles = {first.id: {}, second.id: {}}
        hass.data[club.family.KEY] = (None, profiles, asyncio.Lock())
        today = club.dt.now().date()
        when = (today + club.timedelta(days=1)).isoformat()
        plan = dict(type="plan", name="Suppe", day=when, items=["Løg", "Vand"], done=[True, False])
        plan["id"]="p"
        dish = dict(type="dish", id="d", name="Andet", items=["Løg","Ris","Æg"])
        goods = [dict(type="inventory", name=name, qty=n, minimum=1, place="Privat")
                 for name,n in (("løg",1),("Æg",0),("Ris",3),("Skjult",4))]
        hass.data[club.KEY] = (None, {"kitchen":[plan,dish],"lists":goods})
        check = dict(meal=when,view="pantry",payload={"id":"d"})
        assert await phone(**check) == {"Løg":"low","Ris":"available"}
        await other(**check,op="discard",denied=True)
        assert await phone(meal=when) == {"name":"Suppe","missing":1,"day":when}
        assert await other(meal=today.isoformat()) == {"day":today.isoformat()}
        await phone(meal=(today+club.timedelta(days=7)).isoformat(), denied=True)
        await phone(meal=when, op="plan", denied=True)
        await phone(meal="ugyldig", denied=True)
        del profiles[first.id]
        await tablet(meal=when, denied=True)
        await tablet(**check,denied=True)
        assert await other(**check) == {"Løg":"low","Ris":"available"}
        assert await other(meal=when) == {"name":"Suppe","missing":1,"day":when}
        print("Dagens madplan · dataminimering og ændret adgang OK")

        profiles.update({first.id:"Alex", second.id:"Bo"})
        hass.data[club.family.ACCESS] = {first.id:["tasks"]}
        store = Store(hass, 1, club.KEY)
        hass.data[club.KEY] = (store, {})
        read = {"day":when}
        offer = dict(read, action="offer", kind="Afhentning", name="Ved hallen", at="15:30")
        assert await other(ride=offer, op="ride") == "invalid"
        assert await phone(ride={**offer, "at":"25:00"}, op="ride") == "invalid"
        row = (await phone(ride=offer, op="ride"))["rides"][0]
        assert await phone(ride=offer, op="ride") == "invalid"
        assert row["cancel"] and row["driver"] is None
        ref = dict(read, id=row["id"], revision=row["revision"])
        assert (await other(ride=dict(ref, action="decline"), op="ride"))["rides"][0]["declined"]
        assert not (await tablet(ride=read))["rides"][0]["declined"]
        assert not (await other(ride=dict(ref, action="reconsider"), op="ride"))["rides"][0]["declined"]
        claim = dict(ref, action="accept")
        results = await asyncio.gather(phone(ride=claim, op="ride"), other(ride=claim, op="ride"))
        assert results.count("invalid")==1
        winner, loser = (other, phone) if results[0]=="invalid" else (phone, other)
        saved = await Store(hass, 1, club.KEY).async_load()
        hass.data[club.KEY] = (store, saved)
        row = (await winner(ride=read))["rides"][0]
        assert row["mine"] and row["driver"] in ("Alex","Bo")
        assert not (await loser(ride=read))["rides"][0]["mine"]
        release = dict(ref, revision=row["revision"], action="release")
        assert await loser(ride=release, op="ride")=="invalid"
        assert not (await winner(ride=release, op="ride"))["rides"][0]["driver"]
        assert await phone(ride=claim, op="ride")=="invalid"
        ref["revision"] = (await phone(ride=read))["rides"][0]["revision"]
        del profiles[second.id]
        await other(ride=read, denied=True)
        await other(ride=dict(ref, action="accept"), op="ride", denied=True)
        assert not (await phone(ride=dict(ref, action="cancel"), op="ride"))["rides"]
        print("Transport · samtidig accept, privat afslag, fortrydelse, adgang og lagring OK")

        websocket_api.async_register_command(hass, notify.inbox)
        members = {first.id:{}, second.id:{}}
        hass.data[notify.FAMILY] = (None, members)
        hass.data[notify.media.KEY] = (None, {})
        profiles = {uid:{} for uid in members}
        for profile in profiles.values():
            notify.add(profile, "board", "Fælles opslag")
        store = Store(hass, 1, notify.KEY)
        box = hass.data[notify.KEY] = notify.Inbox(hass, store, profiles)
        old = (await phone(action="list"))["items"][0]["id"]
        notify.add(box.data[first.id], "board", "Senere opslag")
        new = (await tablet(action="list"))["items"][0]["id"]
        await asyncio.gather(phone(action="read", shown=[old]), tablet(action="snooze", item=new))
        assert await phone(action="count") == {"count":0}
        assert await other(action="count") == {"count":1}
        assert (await other(action="resume", item=new))["items"][0]["id"] not in (old,new)
        saved = (await Store(hass, 1, notify.KEY).async_load())[first.id]["items"]
        assert saved[1]["read"] and not saved[0]["read"] and saved[0]["until"] > 0
        await phone(action="resume", item=new)
        assert await tablet(action="count") == {"count":1}
        del members[first.id]
        assert await phone(action="count") == {"count":0}
        assert (await tablet(action="list"))["items"] == []
        print("Indbakke · samtidige handlinger, lagring, adskilt konto og adgangsskift OK")


async def main(config):
    hass = HomeAssistant(config)
    loader.async_setup(hass)
    hass.config.skip_pip = True
    await bootstrap.async_from_config_dict({
        "homeassistant":{"latitude":55,"longitude":12,"time_zone":"Europe/Copenhagen","elevation":1,"unit_system":"metric"},
        "http":{"server_host":"127.0.0.1","server_port":8124},
        "frontend":{}, "websocket_api":{},
    }, hass)
    try:
        async with asyncio.timeout(30):
            await clients(hass)
    finally:
        await hass.async_stop(force=True)


with tempfile.TemporaryDirectory(prefix="homemate-accounts-") as directory:
    asyncio.run(main(directory))
