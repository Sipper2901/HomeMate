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
    await call(0, change=dict(change, name=""))
    assert not saved
    store.async_save.assert_awaited_with({})
    print("Familieprofiler og adgang OK")


if __name__ == "__main__":
    asyncio.run(test())
