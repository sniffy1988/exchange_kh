"""Diagnostics support."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: ConfigEntry
) -> dict[str, Any]:
    """Return diagnostics for a config entry."""
    coordinator = entry.runtime_data
    data = coordinator.data if coordinator else None
    if not data:
        return {"coordinator_data": None}

    def _summary(bank: str) -> dict[str, Any]:
        block = data.get(bank, {})
        rates = block.get("rates") or []
        return {
            "available": block.get("available"),
            "stale": block.get("stale"),
            "error": block.get("error"),
            "rate_count": len(rates),
            "sample": rates[:3],
        }

    fs = (entry.options.get("flaresolverr_url") or "").strip()
    return {
        "flaresolverr_url_configured": bool(fs),
        "unex": _summary("unex"),
        "rada": _summary("rada"),
    }