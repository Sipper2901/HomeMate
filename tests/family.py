"""Test membership and storage with lightweight Home Assistant stand-ins."""
import asyncio
from pathlib import Path
import runpy
import sys
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch


async def test():
    api = Mock()
    api.websocket_command.return_value = api.async_response = lambda fn: fn
    modules = {
        "voluptuous": Mock(),
        "homeassistant.components": SimpleNamespace(websocket_api=api),
        "homeassistant.helpers.dispatcher": SimpleNamespace(async_dispatcher_send=Mock()),
        "homeassistant.helpers.storage": SimpleNamespace(Store=Mock()),
    }
    with patch.dict(sys.modules, modules):
        code = runpy.run_path(str(Path(__file__).resolve().parents[1] /
                                 "custom_components/homemate/family.py"))
    store = AsyncMock()
    saved = {}
    accounts = [SimpleNamespace(id=str(i), name=f"Login {i}", is_active=i != 3,
                                system_generated=i == 4, is_owner=i == 0, is_admin=i < 2) for i in range(5)]
    hass = SimpleNamespace(data={code["KEY"]: (store, saved, asyncio.Lock())},
                           auth=SimpleNamespace(async_get_users=AsyncMock(return_value=accounts)))

    async def call(index, **msg):
        connection = Mock(user=accounts[index])
        await code["family"](hass, connection, {"id": 1, **msg})
        return connection

    change = {"account": "1", "name": "Liv"}
    assert (await call(1, change=change)).send_error.called
    for uid in ("3", "4", "missing"):
        assert (await call(0, change=dict(change, account=uid))).send_error.called
    store.async_save.assert_not_awaited()
    admin = await call(0, change=change)
    assert len(admin.send_result.call_args.args[1]["accounts"]) == 3
    (await call(1)).send_result.assert_called_once_with(1, {"members": [{"name": "Liv", "me": True}]})
    (await call(2)).send_result.assert_called_once_with(1, {"members": []})
    hass.data[code["PETS"]] = (AsyncMock(), {})

    async def pet(index, **msg):
        connection = Mock(user=accounts[index])
        await code["pet"](hass, connection, {"id": 3, **msg})
        if connection.send_error.called:
            return connection.send_error.call_args.args[1]
        return connection.send_result.call_args.args[1]

    gift = dict(name="Luna", animal="Pingvin")
    assert await pet(1, account="2", pet=gift) == "unauthorized"
    assert await pet(0, account="2", pet=gift) == "unauthorized"
    assert await pet(0, account="1") == "unauthorized"
    assert await pet(1, pet=dict(gift, color=4, animal="Kat"))
    assert await pet(0, account="1", pet=gift) is None
    assert await pet(1) == dict(gift, color=4, symbol="")
    assert await pet(2) is None
    play_store = AsyncMock()
    hass.data[code["PLAY"]] = (play_store, {})
    async def play(index, **msg):
        connection = Mock(user=accounts[index])
        await code["playtime"](hass, connection, {"id": 4, **msg})
        if connection.send_error.called:
            return connection.send_error.call_args.args[1]
        return connection.send_result.call_args.args[1]

    with patch.dict(code["playtime"].__globals__, play_day=lambda:"2026-03-01"):
        assert await play(1, badge=1) == "locked"
        await asyncio.gather(play(1, action="pairs"), play(1, action="pairs"))
        assert (await play(1))["hearts"] == 1
        assert (await play(2))["hearts"] == 0
        assert (await play(1, badge=1))["badge"] == 1
        assert play_store.async_save.await_count == 2
    with patch.dict(code["playtime"].__globals__, play_day=lambda:"2026-03-02"):
        assert (await play(1))["done"] == []
        assert (await play(1, action="pairs"))["hearts"] == 2

    board_store = AsyncMock()
    hass.data[code["BOARD"]] = (board_store, [])

    async def board(index, **msg):
        connection = Mock(user=accounts[index])
        await code["board"](hass, connection, {"id": 2, **msg})
        if connection.send_error.called:
            return connection.send_error.call_args.args[1]
        return connection.send_result.call_args.args[1]

    assert await board(0) == "unauthorized"
    assert await board(2) == "unauthorized"
    poll = dict(kind="poll", text="Pizza?", options=["Ja", "Nej"])
    assert await board(1, post=dict(poll, options=["Ja", " Ja"])) == "invalid"
    row, = await board(1, post=poll)
    assert "author" not in row and "votes" not in row
    target = row["id"]
    await call(0, change={"account": "2", "name": "Bo"})
    assert await board(2, delete=target) == "unauthorized"
    assert await board(2, vote=dict(id=target, choice=2)) == "invalid"
    await board(2, vote=dict(id=target, choice=0))
    voted, = await board(2, vote=dict(id=target, choice=1))
    assert voted["counts"] == [0, 1] and voted["mine"] == 1
    assert (await board(1))[0]["mine"] is None
    assert await board(2, receipt={"id":target,"seen":True})=="invalid"
    important = (await board(1, post={"kind":"important","text":"Husk nøglen"}))[0]
    receipt = {"id":important["id"], "seen":True}
    assert await board(1, receipt=receipt)=="invalid"
    await asyncio.gather(board(2, receipt=receipt), board(2, receipt=receipt))
    confirmed = (await board(2))[0]
    assert confirmed["confirmed"] and not confirmed["own"] and confirmed["confirmations"]==1
    assert "seen" not in confirmed and "author" not in confirmed
    owner = (await board(1))[0]
    assert owner["own"] and not owner["confirmed"] and owner["confirmations"]==1
    assert (await board(2, receipt={**receipt,"seen":False}))[0]["confirmations"]==0
    await board(2, receipt=receipt)
    await call(0, change={"account": "2", "name": ""})
    assert await board(2, receipt=receipt)=="unauthorized"
    assert (await board(1))[0]["confirmations"]==0
    await board(1, delete=important["id"])
    assert await board(1, receipt=receipt)=="invalid"
    assert await board(2) == "unauthorized"
    assert await board(1, delete=target) == []
    board_store.async_save.assert_awaited_with([])
    await call(0, change=dict(change, name=""))
    assert not saved
    store.async_save.assert_awaited_with({})
    print("Familieprofiler og adgang OK")


if __name__ == "__main__":
    asyncio.run(test())
