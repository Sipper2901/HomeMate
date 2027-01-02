"""Activate bundled modules through their original Home Assistant config flows."""
import asyncio

import voluptuous as vol
from homeassistant.components import websocket_api as ws
from homeassistant.data_entry_flow import FlowResultType

from .install import MODULES, ROOT, inspect_module, install, is_adapter, live_conflicts

LOCK = "homemate_activation_lock"


def managed(domain):
    return (inspect_module(domain) == "current"
            and is_adapter(ROOT.parent / domain, domain))


def setup(hass):
    hass.data[LOCK] = asyncio.Lock()
    ws.async_register_command(hass, activate)
    ws.async_register_command(hass, combine)


def _combine(domains):
    for domain in domains:
        if not is_adapter(ROOT / "pakke" / domain, domain):
            raise ValueError("Manglende kompatibilitetsfiler")
    # install() checks fingerprints again under the same lock as the options flow.
    install(domains, dict.fromkeys(domains, "update"))


@ws.websocket_command({
    vol.Required("type"): "homemate/combine",
    vol.Required("domains"): vol.All([vol.In(MODULES)], vol.Length(min=1, max=len(MODULES))),
})
@ws.async_response
async def combine(hass, connection, msg):
    user = connection.user
    if not user.is_admin or not user.is_active or user.system_generated:
        connection.send_error(msg["id"], "unauthorized", "Kun administratorer kan samle moduler.")
        return
    async with hass.data[LOCK]:
        states = hass.data["homemate_packages"]
        domains = list(dict.fromkeys(msg["domains"]))
        if (not hass.config_entries.async_loaded_entries("homemate")
                or any(states.get(d) != "update" for d in domains)):
            connection.send_error(msg["id"], "changed", "Modulstatus er ændret. Kontrollér igen.")
            return
        active = live_conflicts(hass)
        if active is None or active.intersection(domains):
            connection.send_error(msg["id"], "hacs", "Kontrollér de separate installationer i HACS.")
            return
        try:
            await hass.async_add_executor_job(_combine, domains)
        except (OSError, ValueError):
            connection.send_error(msg["id"], "failed", "Kunne ikke samle moduler. Kontrollér filer og skriveadgang.")
            return
        states.update(dict.fromkeys(domains, "restart"))
        connection.send_result(msg["id"], {"restart": domains})


@ws.websocket_command({
    vol.Required("type"): "homemate/activate",
    vol.Required("domain"): vol.In(MODULES),
    vol.Optional("adults"): vol.All(str, vol.Length(max=400)),
    vol.Optional("children"): vol.All(str, vol.Length(max=400)),
    vol.Optional("restore"): bool,
})
@ws.async_response
async def activate(hass, connection, msg):
    user = connection.user
    domain = msg["domain"]
    if not user.is_admin or not user.is_active or user.system_generated:
        connection.send_error(msg["id"], "unauthorized", "Kun administratorer kan aktivere moduler.")
        return
    async with hass.data[LOCK]:
        entries = hass.config_entries
        flow = entries.flow
        if not entries.async_loaded_entries("homemate") or hass.data["homemate_packages"].get(domain) != "current":
            connection.send_error(msg["id"], "not_ready", "Kontrollér modulstatus og genstart Home Assistant.")
            return
        try:
            allowed = await hass.async_add_executor_job(managed, domain)
        except (ValueError, OSError):
            allowed = False
        if not allowed:
            connection.send_error(msg["id"], "unmanaged", "Brug modulets egen opsætning i Home Assistant.")
            return
        if entries.async_entries(domain) or flow.async_progress_by_handler(domain):
            connection.send_error(msg["id"], "exists", "Modulet findes allerede eller er ved at blive sat op.")
            return
        step = await flow.async_init(domain, context={"source": "user"})
        flow_id = step.get("flow_id")
        try:
            data = {}
            if domain == "menumate":
                if step["type"] == FlowResultType.MENU and "restore" in step.get("menu_options", []):
                    if not msg.get("restore"):
                        connection.send_result(msg["id"], {"restore_available": True})
                        return
                    step = await flow.async_configure(flow_id, {"next_step_id": "restore"})
                elif not msg.get("restore") and step.get("step_id") == "people":
                    data = {k: msg[k] for k in ("adults", "children") if msg.get(k)}
                else:
                    connection.send_error(msg["id"], "setup", "Åbn MenuMates opsætning i Home Assistant.")
                    return
            if step["type"] == FlowResultType.FORM and step.get("step_id") == (
                "people" if domain == "menumate" else "user"
            ):
                step = await flow.async_configure(flow_id, data)
            if step["type"] != FlowResultType.CREATE_ENTRY:
                error = "Kontrollér navnene. Skriv børns alder efter navnet." if step.get("errors") else (
                    "Gennemfør opsætningen i Home Assistant.")
                connection.send_error(msg["id"], "setup", error)
                return
            connection.send_result(msg["id"], {"loaded": step["result"].state.value == "loaded"})
        finally:
            if flow_id and any(item["flow_id"] == flow_id for item in flow.async_progress_by_handler(domain)):
                flow.async_abort(flow_id)
