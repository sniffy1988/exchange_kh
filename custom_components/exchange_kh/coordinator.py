"""Data update coordinator."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict
from datetime import timedelta
from typing import Any

from aiohttp import ClientSession
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_FLARESOLVERR_URL,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
)
from .models import ExchangeRate
from .rada import async_fetch_rada_rates
from .unex import async_fetch_unex_rates

_LOGGER = logging.getLogger(__name__)


def _scan_interval_minutes(entry: ConfigEntry) -> int:
    return int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL))


def _flaresolverr_url(entry: ConfigEntry) -> str | None:
    raw = str(entry.options.get(CONF_FLARESOLVERR_URL, "") or "").strip()
    return raw or None


class ExchangeKhCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch Unex and Rada bank rates."""

    def __init__(
        self, hass: HomeAssistant, entry: ConfigEntry, session: ClientSession
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(minutes=_scan_interval_minutes(entry)),
            always_update=True,
        )
        self._session = session
        self._last_unex: list[ExchangeRate] | None = None
        self._last_rada: list[ExchangeRate] | None = None

    def update_scan_interval(self, entry: ConfigEntry) -> None:
        """Apply a new polling interval from config entry options."""
        self.update_interval = timedelta(minutes=_scan_interval_minutes(entry))

    async def _async_update_data(self) -> dict[str, Any]:
        unex_error: str | None = None
        rada_error: str | None = None
        unex_rates = self._last_unex
        rada_rates = self._last_rada

        unex_timeout = 180 if _flaresolverr_url(self.config_entry) else 45

        async def fetch_unex() -> None:
            nonlocal unex_rates, unex_error
            try:
                async with asyncio.timeout(unex_timeout):
                    unex_rates = await async_fetch_unex_rates(
                        self._session, _flaresolverr_url(self.config_entry)
                    )
                self._last_unex = unex_rates
                unex_error = None
            except TimeoutError:
                unex_error = "timeout"
                _LOGGER.warning("Unex fetch timed out after %ss", unex_timeout)
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001 — keep last good bank data
                unex_error = str(err)
                _LOGGER.warning("Unex fetch failed: %s", err)

        async def fetch_rada() -> None:
            nonlocal rada_rates, rada_error
            try:
                async with asyncio.timeout(60):
                    rada_rates = await async_fetch_rada_rates(self._session)
                self._last_rada = rada_rates
                rada_error = None
            except TimeoutError:
                rada_error = "timeout"
                _LOGGER.warning("Rada fetch timed out")
            except asyncio.CancelledError:
                raise
            except Exception as err:  # noqa: BLE001
                rada_error = str(err)
                _LOGGER.warning("Rada fetch failed: %s", err)

        await asyncio.gather(fetch_unex(), fetch_rada())

        if unex_error and rada_error and not unex_rates and not rada_rates:
            raise UpdateFailed(f"Unex: {unex_error}; Rada: {rada_error}")

        unex_payload = [asdict(rate) for rate in (unex_rates or [])]
        rada_payload = [asdict(rate) for rate in (rada_rates or [])]

        _LOGGER.debug(
            "Fetched rates: unex=%s rada=%s", len(unex_payload), len(rada_payload)
        )

        return {
            "unex": {
                "available": bool(unex_payload),
                "stale": unex_error is not None,
                "rates": unex_payload,
                "error": unex_error,
            },
            "rada": {
                "available": bool(rada_payload),
                "stale": rada_error is not None,
                "rates": rada_payload,
                "error": rada_error,
            },
        }