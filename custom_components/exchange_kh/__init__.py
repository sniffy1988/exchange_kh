"""Kharkiv exchange rates integration."""

from __future__ import annotations

import logging

from homeassistant.components import persistent_notification
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceResponse
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from .const import CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL, DOMAIN
from .coordinator import ExchangeKhCoordinator

_LOGGER = logging.getLogger(__name__)

PLATFORMS = [Platform.SENSOR]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up from config entry."""
    if CONF_SCAN_INTERVAL not in entry.options:
        hass.config_entries.async_update_entry(
            entry,
            options={**entry.options, CONF_SCAN_INTERVAL: DEFAULT_SCAN_INTERVAL},
        )

    session = async_get_clientsession(hass)
    coordinator = ExchangeKhCoordinator(hass, entry, session)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    data = coordinator.data or {}
    unex_count = len(data.get("unex", {}).get("rates") or [])
    rada_count = len(data.get("rada", {}).get("rates") or [])
    _LOGGER.info("Loaded %s Unex rates and %s Rada rates", unex_count, rada_count)

    unex_error = str(data.get("unex", {}).get("error") or "")
    if unex_count == 0 and "403" in unex_error:
        persistent_notification.async_create(
            hass,
            (
                "Unex Bank returns HTTP 403 (Cloudflare bot protection) from Home "
                "Assistant, so Unex sensors cannot be updated. Rada Bank rates are "
                "still loaded normally."
            ),
            title="Kharkiv Exchange Rates — Unex blocked",
            notification_id=f"{DOMAIN}_unex_403",
        )

    async def _async_refresh(_: ServiceResponse) -> None:
        await coordinator.async_request_refresh()

    entry.async_on_unload(
        hass.services.async_register(DOMAIN, "refresh", _async_refresh)
    )
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload config entry."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload on option changes."""
    await async_unload_entry(hass, entry)
    await async_setup_entry(hass, entry)