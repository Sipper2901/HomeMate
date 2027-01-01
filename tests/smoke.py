"""Run in a disposable directory with the suite unpacked."""
import asyncio
from pathlib import Path
import sys
import logging
from homeassistant import config_entries, loader, bootstrap
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType

async def main():
    directory = Path.cwd()
    assert (directory / "custom_components/homemate").is_dir()
    assert not (directory / ".storage").exists()
    sys.path.insert(0, str(directory))
    hass = HomeAssistant(str(directory))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    await bootstrap.async_from_config_dict({"homeassistant":{"latitude":55,"longitude":12,"time_zone":"Europe/Copenhagen","elevation":1,"unit_system":"metric"}}, hass)
    try:
        for domain in ("homemate","fixmate","postmate","printmate","barmate","roommate","wattmate","menumate"):
            flow = await hass.config_entries.flow.async_init(domain,context={"source":"user"})
            print(domain,flow["type"],flush=True)
            assert flow["type"] in (FlowResultType.FORM, FlowResultType.MENU)
            data = {"adults": "Alex"} if domain == "menumate" else {}
            result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
            entry = result["result"]
            print(domain, entry.state,flush=True)
            assert entry.state == config_entries.ConfigEntryState.LOADED
        from custom_components.homemate import modules, MODULES
        from types import SimpleNamespace
        for admin in (True, False):
            status = {}
            connection = SimpleNamespace(user=SimpleNamespace(is_admin=admin), send_result=lambda _, value: status.update(value))
            modules(hass, connection, {"id": 1})
            assert set(status) == set(MODULES)
            assert all(item["loaded"] and bool(item["entries"]) == admin for item in status.values())
        for entry in hass.config_entries.async_entries():
            assert await hass.config_entries.async_set_disabled_by(entry.entry_id,config_entries.ConfigEntryDisabler.USER)
            assert await hass.config_entries.async_set_disabled_by(entry.entry_id,None)
            assert entry.state == config_entries.ConfigEntryState.LOADED
        print("PASS", flush=True)
    finally:
        await hass.async_stop(force=True)

logging.basicConfig(level=logging.INFO)
asyncio.run(main())
