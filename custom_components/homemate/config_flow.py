"""Modulvalg ved installation og senere ændringer."""
from functools import partial
import logging
import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from . import refresh_packages
from .install import choices, install, restorable, transferable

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
        options = [
            {"value": name, "label": name[:-4].capitalize() + "Mate" +
             (" · opdatering" if state == "update" else "")}
            for name, state in self.states.items() if state == "update" or (state == "new" and step == "init")
        ]
        schema = {}
        if step == "init":
            originals = await self.hass.async_add_executor_job(transferable)
            if originals:
                schema[vol.Optional("transfer", default=[])] = selector.SelectSelector(
                    selector.SelectSelectorConfig(options=originals, multiple=True,
                        mode=selector.SelectSelectorMode.LIST)
                )
                schema[vol.Optional("independent", default=False)] = selector.BooleanSelector()
        if "update" in self.states.values():
            schema[vol.Optional("update_all", default=False)] = selector.BooleanSelector()
        backups = await self.hass.async_add_executor_job(restorable)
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
        return self.async_show_form(step_id=step, data_schema=vol.Schema(schema), errors=errors)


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
