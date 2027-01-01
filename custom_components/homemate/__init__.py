"""HomeMate bruger Home Assistants eksisterende integrationsposter."""
from pathlib import Path

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback

from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_custom_components
from . import club, activity, automation, appointments, family, household, media, music, notify
from .install import MODULES, choices

URL = "/homemate-assets/0.9.1-dev"


async def refresh_packages(hass):
    known = await async_get_custom_components(hass)
    states = await hass.async_add_executor_job(choices)
    hass.data["homemate_packages"] = {
        domain: state if domain in known or state in ("new", "unavailable") else "restart"
        for domain, state in states.items()
    }


async def async_setup(hass, config):
    await refresh_packages(hass)
    await hass.http.async_register_static_paths([
        StaticPathConfig(URL, str(Path(__file__).parent / "frontend"), True)
    ])
    websocket_api.async_register_command(hass, modules)
    await appointments.setup(hass)
    await family.setup(hass)
    await club.setup(hass)
    await household.setup(hass)
    await media.setup(hass)
    await notify.setup(hass)
    await music.setup(hass)
    await activity.setup(hass)
    await automation.setup(hass)
    return True


@websocket_api.websocket_command({vol.Required("type"): "homemate/modules"})
@callback
def modules(hass, connection, msg):
    result = {"_rights": family.grants(hass, connection.user)}
    for domain in MODULES:
        entries = hass.config_entries.async_entries(domain, include_ignore=False)
        loaded = any(e.state.value == "loaded" for e in entries)
        if loaded or connection.user.is_admin:
            result[domain] = {
                "loaded": loaded,
                "entries": [
                    {"id": e.entry_id, "disabled": e.disabled_by, "state": e.state.value}
                    for e in entries
                ] if connection.user.is_admin else [],
            }
            if loaded and domain == "wattmate":
                price = er.async_get(hass).async_get_entity_id("sensor", domain, "price")
                if price and connection.user.permissions.check_entity(price, "read"):
                    result[domain]["price_entity"] = price
            if connection.user.is_admin:
                result[domain]["package"] = hass.data["homemate_packages"][domain]
    connection.send_result(msg["id"], result)


async def async_setup_entry(hass, entry):
    await panel_custom.async_register_panel(
        hass, frontend_url_path="homemate", webcomponent_name="homemate-panel",
        sidebar_title="HomeMate", sidebar_icon="mdi:home-heart",
        module_url=f"{URL}/panel.js", embed_iframe=False, require_admin=False,
    )
    hass.data["homemate_record"] = hass.data[activity.KEY].record
    notify.start(hass, entry)
    music.start(hass, entry)
    hass.data[automation.KEY].listen(entry)
    entry.async_on_unload(hass.data[automation.KEY].stop)
    entry.async_on_unload(lambda: frontend.async_remove_panel(hass, "homemate"))
    return True


async def async_unload_entry(hass, entry):
    hass.data.pop("homemate_record", None)
    return True
