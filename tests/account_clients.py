"""Exercise HomeMate's account key through three local HA WebSocket clients."""
import asyncio
from contextlib import AsyncExitStack
from pathlib import Path
import tempfile

from aiohttp import ClientSession
from homeassistant import bootstrap, loader
from homeassistant.core import HomeAssistant
from homeassistant.components.frontend.storage import async_user_store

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

            async def call(value=None):
                nonlocal seq
                seq += 1
                request = {"type":"frontend/get_user_data","key":KEY,"id":seq}
                if value is not None:
                    request.update(type="frontend/set_user_data", value=value)
                await ws.send_json(request)
                response = await ws.receive_json()
                assert response["success"] and response["id"] == seq, response.get("error")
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
