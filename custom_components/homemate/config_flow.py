"""Modulvalg ved installation og senere ændringer."""
import logging
import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from . import refresh_packages
from .install import choices, install

_LOGGER = logging.getLogger(__name__)


class ModuleForm:
    async def show_modules(self, step, user_input):
        errors = {}
        if user_input is not None:
            selected = user_input.get("modules", [])
            try:
                if selected:
                    await self.hass.async_add_executor_job(install, selected, self.states)
                    await refresh_packages(self.hass)
                    for domain in selected:
                        self.hass.data["homemate_packages"][domain] = "restart"
            except (OSError, ValueError, KeyError):
                _LOGGER.exception("Kunne ikke installere moduler")
                errors["base"] = "install_failed"
            else:
                return self.async_create_entry(
                    title="HomeMate" if step == "user" else "", data={}
                )
        self.states = await self.hass.async_add_executor_job(choices)
        options = [
            {"value": name, "label": name[:-4].capitalize() + "Mate" +
             (" · opdatering" if state == "update" else "")}
            for name, state in self.states.items() if state in ("new", "update")
        ]
        schema = {}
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
