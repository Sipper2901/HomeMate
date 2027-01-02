"""HomeMate bruger Home Assistants eksisterende integrationsposter."""
from pathlib import Path

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback

from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_custom_components
from . import activation, club, activity, automation, appointments, family, household, media, music, notify
from .install import MODULES, choices, prepare

URL = "/homemate-assets/0.9.5.dev0"


async def refresh_packages(hass):
    known = await async_get_custom_components(hass)
    states = await hass.async_add_executor_job(choices)
    previous = hass.data.get("homemate_packages", {})
    hass.data["homemate_packages"] = {
        domain: "restart" if previous.get(domain) == "restart" or (
            domain not in known and state not in ("new", "unavailable")
        ) else state
        for domain, state in states.items()
    }


async def async_setup(hass, config):
    await refresh_packages(hass)
    await hass.http.async_register_static_paths([
        StaticPathConfig(URL, str(Path(__file__).parent / "frontend"), True)
    ])
    websocket_api.async_register_command(hass, modules)
    websocket_api.async_register_command(hass, module_check)
    activation.setup(hass)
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


def module_inventory(hass):
    """Stable identifiers only. Never copy configuration or credentials."""
    registry = er.async_get(hass)
    return {
        domain: {
            entry.entry_id: sorted(
                entity.entity_id for entity in er.async_entries_for_config_entry(registry, entry.entry_id)
            )
            for entry in hass.config_entries.async_entries(domain, include_ignore=False)
        }
        for domain in MODULES
    }


@websocket_api.websocket_command({vol.Required("type"): "homemate/module_check"})
@websocket_api.async_response
async def module_check(hass, connection, msg):
    if not connection.user.is_admin:
        connection.send_error(msg["id"], "unauthorized", "Kun administratorer kan kontrollere moduler.")
        return
    states = await hass.async_add_executor_job(choices)
    inventory = module_inventory(hass)
    result = {}
    for domain, entries in inventory.items():
        state = states[domain]
        if state in ("current", "update", "external") and hass.data["homemate_packages"].get(domain) == "restart":
            state = "restart"
        result[domain] = {"package": state, "entries": entries}
    connection.send_result(msg["id"], result)


async def async_setup_entry(hass, entry):
    states = hass.data["homemate_packages"]
    candidates = [domain for domain in MODULES if states.get(domain) in ("new", "update")]
    if candidates:
        # A missing folder with an existing entry may belong to another installation.
        protected = {name for name in candidates if hass.config_entries.async_entries(name)
                     or name in hass.config.components}
        changed = await hass.async_add_executor_job(prepare, candidates, Path(__file__).parent, protected)
        for domain in changed:
            states[domain] = "restart" if states[domain] == "new" else "current"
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
