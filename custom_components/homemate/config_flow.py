"""Modulvalg ved installation og senere ændringer."""
from functools import partial
import logging
import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from . import refresh_packages
from .install import choices, install, live_conflicts, registration_conflicts, restorable, transferable

_LOGGER = logging.getLogger(__name__)


class ModuleForm:
    async def show_modules(self, step, user_input):
        errors = {}
        if user_input is not None:
            selected = list(user_input.get("modules", []))
            if user_input.get("update_all"):
                selected.extend(name for name, state in self.states.items()
                                if state == "update" and name not in selected)
            restore = user_input.get("restore", [])
            transfer = user_input.get("transfer", [])
            if transfer and (step != "init" or not user_input.get("independent")
                             or selected or restore or user_input.get("update_all")):
                errors["base"] = "transfer_only"
            active = live_conflicts(self.hass)
            requested = set(selected) | set(restore) | set(transfer)
            if requested and (active is None or active & requested):
                errors["base"] = "hacs_conflict"
            try:
                if not errors and (selected or restore or transfer):
                    await self.hass.async_add_executor_job(partial(
                        install, selected, self.states, restore=restore, transfer=transfer))
                    await refresh_packages(self.hass)
                    for domain in [*selected, *restore, *transfer]:
                        self.hass.data["homemate_packages"][domain] = "restart"
            except (OSError, ValueError, KeyError):
                _LOGGER.exception("Kunne ikke installere moduler")
                errors["base"] = "install_failed"
            if not errors:
                return self.async_create_entry(
                    title="HomeMate" if step == "user" else "", data={}
                )
        self.states = await self.hass.async_add_executor_job(choices)
        conflicts = await registration_conflicts(self.hass)
        blocked = set(self.states) if conflicts is None else conflicts
        missing = {name for name, state in self.states.items() if state == "new"
                   and (self.hass.config_entries.async_entries(name) or name in self.hass.config.components)}
        for name in blocked | missing:
            self.states[name] = "protected"
        options = [
            {"value": name, "label": name[:-4].capitalize() + "Mate" +
             (" · opdatering" if state == "update" else "")}
            for name, state in self.states.items() if state == "update" or (state == "new" and step == "init")
        ]
        schema = {}
        originals = []
        if step == "init":
            originals = await self.hass.async_add_executor_job(transferable)
            originals = [item for item in originals if item["value"] not in blocked]
            if originals:
                schema[vol.Optional("transfer", default=[])] = selector.SelectSelector(
                    selector.SelectSelectorConfig(options=originals, multiple=True,
                        mode=selector.SelectSelectorMode.LIST)
                )
                schema[vol.Optional("independent", default=False)] = selector.BooleanSelector()
        if "update" in self.states.values():
            schema[vol.Optional("update_all", default=False)] = selector.BooleanSelector()
        backups = await self.hass.async_add_executor_job(restorable)
        backups = [name for name in backups if name not in blocked]
        if backups:
            schema[vol.Optional("restore", default=[])] = selector.SelectSelector(
                selector.SelectSelectorConfig(options=[
                    {"value": name, "label": name[:-4].capitalize() + "Mate"} for name in backups
                ], multiple=True, mode=selector.SelectSelectorMode.LIST)
            )
        if options:
            schema[vol.Optional("modules", default=[])] = selector.SelectSelector(
                selector.SelectSelectorConfig(options=options, multiple=True,
                    mode=selector.SelectSelectorMode.LIST)
            )
        notes = []
        def describe(label, names):
            if names:
                notes.append(label + " · " + ", ".join(n[:-4].capitalize() + "Mate" for n in sorted(names)))
        if conflicts is None:
            notes.append("HACS-registeret kunne ikke læses. Filændringer er sat på pause.")
        else:
            describe("Installeret separat via HACS – bevares", conflicts)
        describe("Mappe mangler – kontrollér din sikkerhedskopi", missing)
        describe("Lokale ændringer eller ukendt version – bevares",
                 {n for n, s in self.states.items() if s in ("changed", "external")}
                 - {item["value"] for item in originals})
        describe("Genstart Home Assistant", {n for n, s in self.hass.data.get(
            "homemate_packages", {}).items() if s == "restart"})
        return self.async_show_form(step_id=step, data_schema=vol.Schema(schema), errors=errors,
                                    description_placeholders={"status": "\n\n".join(notes)})


class HomeMateFlow(ModuleForm, ConfigFlow, domain="homemate"):
    async def async_step_user(self, user_input=None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        return await self.show_modules("user", user_input)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return ModuleOptions()


class ModuleOptions(ModuleForm, OptionsFlow):
    async def async_step_init(self, user_input=None):
        return await self.show_modules("init", user_input)
