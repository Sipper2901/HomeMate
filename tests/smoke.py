"""Kør i en tom testmappe med den udpakkede installation."""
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
    phase = sys.argv[1]
    assert phase in ("install", "start", "restart")
    assert (directory / "custom_components/homemate/pakke").is_dir()
    assert (directory / ".homemate-test").is_file()
    if phase == "install":
        assert not (directory / ".storage").exists()
    sys.path.insert(0, str(directory))
    hass = HomeAssistant(str(directory))
    loader.async_setup(hass)
    hass.config.skip_pip = True
    await bootstrap.async_from_config_dict({"homeassistant":{"latitude":55,"longitude":12,"time_zone":"Europe/Copenhagen","elevation":1,"unit_system":"metric"}}, hass)
    try:
        from custom_components.homemate import MODULES
        if phase == "restart":
            options = hass.config_entries.options
            entry = hass.config_entries.async_entries("homemate")[0]
            form = await options.async_init(entry.entry_id)
            assert form["type"] == FlowResultType.FORM
            assert len(hass.config_entries.async_entries("homemate")) == 1
        if phase == "install":
            flow = await hass.config_entries.flow.async_init("homemate", context={"source":"user"})
            result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"modules":list(MODULES[:-1])})
            assert result["result"].state == config_entries.ConfigEntryState.LOADED, result
            assert not (directory / "custom_components" / MODULES[-1]).exists()
            options = hass.config_entries.options
            flow = await options.async_init(result["result"].entry_id)
            more = await options.async_configure(flow["flow_id"], {"modules":[MODULES[-1]]})
            assert more["type"] == FlowResultType.CREATE_ENTRY, more
            assert all((directory / "custom_components" / d / "manifest.json").is_file() for d in MODULES)
            print("Installation OK")
            return
        assert hass.config_entries.async_entries("homemate")[0].state == config_entries.ConfigEntryState.LOADED
        for domain in MODULES if phase == "start" else ():
            flow = await hass.config_entries.flow.async_init(domain,context={"source":"user"})
            print(domain,flow["type"],flush=True)
            assert flow["type"] in (FlowResultType.FORM, FlowResultType.MENU)
            data = {"adults": "Alex"} if domain == "menumate" else {}
            result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
            entry = result["result"]
            print(domain, entry.state,flush=True)
            assert entry.state == config_entries.ConfigEntryState.LOADED
        from homeassistant.components.frontend import DATA_PANELS
        panels = hass.data[DATA_PANELS]
        assert panels["homemate"].sidebar_title == "HomeMate"
        assert all(panels[d].sidebar_title is None for d in MODULES if d != "menumate")
        from custom_components.homemate import modules, MODULES
        from types import SimpleNamespace
        for admin in (True, False):
            status = {}
            connection = SimpleNamespace(user=SimpleNamespace(is_admin=admin, permissions=SimpleNamespace(check_entity=lambda *_: admin)), send_result=lambda _, value: status.update(value))
            modules(hass, connection, {"id": 1})
            assert ("price_entity" in status["wattmate"]) == admin
            assert set(status) == set(MODULES)
            assert all(item["loaded"] and bool(item["entries"]) == admin for item in status.values())
        for entry in hass.config_entries.async_entries():
            if entry.domain not in (*MODULES, "homemate"):
                continue
            assert await hass.config_entries.async_set_disabled_by(entry.entry_id,config_entries.ConfigEntryDisabler.USER)
            assert await hass.config_entries.async_set_disabled_by(entry.entry_id,None)
            assert entry.state == config_entries.ConfigEntryState.LOADED
        print("PASS", flush=True)
    finally:
        await hass.async_stop(force=True)

logging.basicConfig(level=logging.ERROR)
asyncio.run(main())
