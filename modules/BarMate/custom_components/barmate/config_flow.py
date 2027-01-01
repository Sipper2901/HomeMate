"""Opsætning: kun et navn til skiltet. Resten stilles i baren selv."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

from .const import DOMAIN


class BarMateConfigFlow(ConfigFlow, domain=DOMAIN):
    """Åbn baren med ét tryk."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                title="BarMate", data={"name": user_input.get("name", "")}
            )
        return self.async_show_form(
            step_id="user", data_schema=vol.Schema({vol.Optional("name", default=""): str})
        )
