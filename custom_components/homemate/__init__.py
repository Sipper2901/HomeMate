"""HomeMate uses the existing Home Assistant config entries as source of truth."""
from pathlib import Path

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback

MODULES = ("menumate", "barmate", "fixmate", "postmate", "printmate", "roommate", "wattmate")
URL = "/homemate-assets/v1"


async def async_setup(hass, config):
    await hass.http.async_register_static_paths([
        StaticPathConfig(URL, str(Path(__file__).parent / "frontend"), True)
    ])
    websocket_api.async_register_command(hass, modules)
    return True


@websocket_api.websocket_command({vol.Required("type"): "homemate/modules"})
@callback
def modules(hass, connection, msg):
    result = {}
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
    connection.send_result(msg["id"], result)


async def async_setup_entry(hass, entry):
    await panel_custom.async_register_panel(
        hass, frontend_url_path="homemate", webcomponent_name="homemate-panel",
        sidebar_title="HomeMate", sidebar_icon="mdi:home-heart",
        module_url=f"{URL}/panel.js", embed_iframe=False, require_admin=False,
    )
    entry.async_on_unload(lambda: frontend.async_remove_panel(hass, "homemate"))
    return True


async def async_unload_entry(hass, entry):
    return True
