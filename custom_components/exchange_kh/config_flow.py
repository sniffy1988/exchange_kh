"""Config flow for Kharkiv exchange rates."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_FLARESOLVERR_URL,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    FLARESOLVERR_URL_EXAMPLE,
)

STEP_USER_DATA_SCHEMA = vol.Schema({})


class ExchangeKhConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle config flow."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        if user_input is not None:
            return self.async_create_entry(
                title="Kharkiv exchange rates",
                data={},
                options={
                    CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL,
                    CONF_FLARESOLVERR_URL: "",
                },
            )

        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        return self.async_show_form(step_id="user", data_schema=STEP_USER_DATA_SCHEMA)

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> ExchangeKhOptionsFlowHandler:
        """Options flow."""
        return ExchangeKhOptionsFlowHandler(config_entry)


class ExchangeKhOptionsFlowHandler(config_entries.OptionsFlow):
    """Options for scan interval and FlareSolverr."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        self._entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Manage options."""
        if user_input is not None:
            merged = {
                **self._entry.options,
                CONF_SCAN_INTERVAL: user_input[CONF_SCAN_INTERVAL],
                CONF_FLARESOLVERR_URL: (
                    user_input.get(CONF_FLARESOLVERR_URL) or ""
                ).strip(),
            }
            return self.async_create_entry(title="", data=merged)

        current_interval = self._entry.options.get(
            CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL
        )
        current_fs = self._entry.options.get(CONF_FLARESOLVERR_URL, "")

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=int(current_interval),
                ): selector.NumberSelector(
                    selector.NumberSelectorConfig(
                        min=15,
                        max=1440,
                        step=15,
                        mode=selector.NumberSelectorMode.BOX,
                        unit_of_measurement="min",
                    )
                ),
                vol.Optional(
                    CONF_FLARESOLVERR_URL,
                    default=current_fs or FLARESOLVERR_URL_EXAMPLE,
                ): selector.TextSelector(
                    selector.TextSelectorConfig(
                        type=selector.TextSelectorType.URL,
                    )
                ),
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)