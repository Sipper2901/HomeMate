"""HomeMate bruger Home Assistants eksisterende integrationsposter."""
from pathlib import Path

import voluptuous as vol
from homeassistant.components import frontend, panel_custom, websocket_api
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import callback

from homeassistant.helpers import entity_registry as er
from homeassistant.loader import async_get_custom_components
from . import activation, club, activity, automation, appointments, family, household, media, music, notify
from homeassistant.util import dt as dt_util
from .energy import charging, schedule
from .install import MODULES, choices, live_conflicts, prepare, registration_conflicts

URL = "/homemate-assets/0.9.6.1.dev0"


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
    websocket_api.async_register_command(hass, energy_plan)
    websocket_api.async_register_command(hass, energy_charge)
    websocket_api.async_register_command(hass, energy_appliances)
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
                    if hasattr(hass.data.get(domain, {}).get("mate"), "planning_prices"):
                        result[domain]["planning"] = True
            if connection.user.is_admin:
                result[domain]["package"] = hass.data["homemate_packages"][domain]
    connection.send_result(msg["id"], result)


WINDOW = {
    vol.Required("within"): vol.All(int, vol.Range(min=15, max=5760)),
    vol.Optional("after"): vol.All(int, vol.Range(min=0, max=5745)),
}
JOB = vol.Any({
    **WINDOW,
    vol.Required("minutes"): vol.All(int, vol.In(range(15, 1441, 15))),
    vol.Required("kwh"): vol.All(vol.Any(float, int), vol.Range(min=0.01, max=1000)),
    vol.Required("profile"): vol.In(("flat", "early", "late")),
}, {
    **WINDOW,
    vol.Required("machine"): vol.All(str, vol.Length(min=1, max=64)),
})


def _planner(hass, user):
    mate = hass.data.get("wattmate", {}).get("mate")
    price = er.async_get(hass).async_get_entity_id("sensor", "wattmate", "price")
    if (user.is_active and not user.system_generated and price
            and user.permissions.check_entity(price, "read")
            and hass.config_entries.async_loaded_entries("homemate")
            and hass.config_entries.async_loaded_entries("wattmate")
            and hasattr(mate, "planning_prices")):
        return mate
    return None


@websocket_api.websocket_command({vol.Required("type"): "homemate/energy_appliances"})
@callback
def energy_appliances(hass, connection, msg):
    mate = _planner(hass, connection.user)
    if not mate:
        connection.send_error(msg["id"], "denied", "Kontrollér WattMate og adgang til elpriser.")
        return
    names = mate.planning_machines(connection.user) if hasattr(mate, "planning_machines") else {}
    connection.send_result(msg["id"], [{"id": key, "name": name} for key, name in names.items()])


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/energy_plan",
    vol.Required("jobs"): vol.All(list, vol.Length(min=2, max=4), [JOB]),
})
@websocket_api.async_response
async def energy_plan(hass, connection, msg):
    mate = _planner(hass, connection.user)
    jobs = msg["jobs"]
    keys = [job["machine"] for job in jobs if "machine" in job]

    def accessible():
        return not keys or (hasattr(mate, "planning_machines") and
                            set(keys).issubset(mate.planning_machines(connection.user)))

    if mate and len(keys) == len(set(keys)) and accessible():
        now = dt_util.utcnow()
        prepared = [{**job, "rules": mate.planning_rules(job["machine"], now)}
                    if "machine" in job else job for job in jobs]
        result = await hass.async_add_executor_job(schedule, mate.planning_prices(now), now, prepared)
        if _planner(hass, connection.user) is mate and accessible():
            connection.send_result(msg["id"], result)
            return
    connection.send_error(msg["id"], "denied", "Kontrollér adgang og vælg forskellige ledige apparater.")


@websocket_api.websocket_command({
    vol.Required("type"): "homemate/energy_charge",
    **WINDOW,
    vol.Required("kwh"): vol.All(vol.Any(float, int), vol.Range(min=0.01, max=1000)),
    vol.Required("kw"): vol.All(vol.Any(float, int), vol.Range(min=0.01, max=350)),
    vol.Required("quiet"): vol.In(range(24)),
    vol.Required("resume"): vol.In(range(24)),
})
@websocket_api.async_response
async def energy_charge(hass, connection, msg):
    mate = _planner(hass, connection.user)
    if mate:
        now = dt_util.utcnow()
        zone = dt_util.now().tzinfo
        if zone is not None:
            result = await hass.async_add_executor_job(charging, mate.planning_prices(now), now, msg, zone)
            if _planner(hass, connection.user) is mate:
                connection.send_result(msg["id"], result)
                return
    connection.send_error(msg["id"], "denied", "Kontrollér WattMate og adgang til elpriser.")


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
    conflicts = await registration_conflicts(hass)
    inventory = module_inventory(hass)
    result = {}
    for domain, entries in inventory.items():
        state = states[domain]
        if state in ("current", "update", "external") and hass.data["homemate_packages"].get(domain) == "restart":
            state = "restart"
        result[domain] = {"package": state, "entries": entries,
                          "hacs": None if conflicts is None else domain in conflicts}
    connection.send_result(msg["id"], result)


async def async_setup_entry(hass, entry):
    states = hass.data["homemate_packages"]
    active = live_conflicts(hass)
    candidates = [domain for domain in MODULES if states.get(domain) in ("new", "update")
                  and active is not None and domain not in active]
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
