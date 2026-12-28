"""Exchange rate sensors."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ExchangeKhCoordinator


@dataclass(frozen=True, slots=True)
class SensorSpec:
    """Static sensor definition."""

    bank: str
    channel: str
    currency: str
    side: str  # buy | sell | rate
    name_suffix: str


UNEX_SPECS = [
    SensorSpec("unex", "cash_kharkiv", "USD", "buy", "Kharkiv cash USD buy"),
    SensorSpec("unex", "cash_kharkiv", "USD", "sell", "Kharkiv cash USD sell"),
    SensorSpec("unex", "cash_kharkiv", "EUR", "buy", "Kharkiv cash EUR buy"),
    SensorSpec("unex", "cash_kharkiv", "EUR", "sell", "Kharkiv cash EUR sell"),
    SensorSpec("unex", "app", "USD", "buy", "App USD buy"),
    SensorSpec("unex", "app", "USD", "sell", "App USD sell"),
    SensorSpec("unex", "app", "EUR", "buy", "App EUR buy"),
    SensorSpec("unex", "app", "EUR", "sell", "App EUR sell"),
    SensorSpec("unex", "card", "USD", "buy", "Card USD buy"),
    SensorSpec("unex", "card", "USD", "sell", "Card USD sell"),
]

RADA_SPECS = [
    SensorSpec("rada", "cash", "USD", "buy", "Cash USD buy"),
    SensorSpec("rada", "cash", "USD", "sell", "Cash USD sell"),
    SensorSpec("rada", "cash", "EUR", "buy", "Cash EUR buy"),
    SensorSpec("rada", "cash", "EUR", "sell", "Cash EUR sell"),
    SensorSpec("rada", "cash", "PLN", "buy", "Cash PLN buy"),
    SensorSpec("rada", "cash", "PLN", "sell", "Cash PLN sell"),
    SensorSpec("rada", "rb24", "USD", "buy", "RB24 USD buy"),
    SensorSpec("rada", "rb24", "USD", "sell", "RB24 USD sell"),
    SensorSpec("rada", "rb24", "EUR", "buy", "RB24 EUR buy"),
    SensorSpec("rada", "rb24", "EUR", "sell", "RB24 EUR sell"),
    SensorSpec("rada", "card", "USD", "buy", "Card USD buy"),
    SensorSpec("rada", "card", "USD", "sell", "Card USD sell"),
    SensorSpec("rada", "card", "EUR", "buy", "Card EUR buy"),
    SensorSpec("rada", "card", "EUR", "sell", "Card EUR sell"),
    SensorSpec("rada", "conv", "EUR/USD", "buy", "Conversion EUR/USD buy"),
    SensorSpec("rada", "conv", "EUR/USD", "sell", "Conversion EUR/USD sell"),
    SensorSpec("rada", "nbu", "USD", "rate", "NBU USD"),
    SensorSpec("rada", "nbu", "EUR", "rate", "NBU EUR"),
    SensorSpec("rada", "nbu", "PLN", "rate", "NBU PLN"),
]

DEVICE_NAMES = {
    "unex": "Unex Bank",
    "rada": "Rada Bank",
}

DEVICE_IDENTIFIERS = {
    "unex": {(DOMAIN, "unex_bank")},
    "rada": {(DOMAIN, "rada_bank")},
}


def _rate_lookup(
    rates: list[dict[str, Any]], channel: str, currency: str
) -> dict[str, Any] | None:
    for rate in rates:
        if rate.get("channel") == channel and rate.get("currency") == currency:
            return rate
    return None


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors from a config entry."""
    coordinator: ExchangeKhCoordinator = entry.runtime_data
    entities = [
        ExchangeRateSensor(coordinator, spec) for spec in UNEX_SPECS + RADA_SPECS
    ]
    async_add_entities(entities)


class ExchangeRateSensor(CoordinatorEntity[ExchangeKhCoordinator], SensorEntity):
    """Bank exchange rate sensor."""

    _attr_has_entity_name = True
    _attr_available = False

    def __init__(self, coordinator: ExchangeKhCoordinator, spec: SensorSpec) -> None:
        """Initialize."""
        super().__init__(coordinator)
        self._spec = spec
        self._attr_unique_id = (
            f"{spec.bank}_{spec.channel}_{spec.currency}_{spec.side}".lower()
            .replace("/", "_")
            .replace(" ", "_")
        )
        self._attr_name = spec.name_suffix
        self._attr_device_info = DeviceInfo(
            identifiers=DEVICE_IDENTIFIERS[spec.bank],
            name=DEVICE_NAMES[spec.bank],
            manufacturer=DEVICE_NAMES[spec.bank],
        )

    @property
    def available(self) -> bool:
        """Per-sensor availability (not tied to the other bank's fetch)."""
        return bool(self._attr_available)

    async def async_added_to_hass(self) -> None:
        """Register with coordinator and apply the latest data."""
        await super().async_added_to_hass()
        self._apply_coordinator_data()

    @callback
    def _handle_coordinator_update(self) -> None:
        """Handle updated coordinator data."""
        self._apply_coordinator_data()

    @callback
    def _apply_coordinator_data(self) -> None:
        data = self.coordinator.data or {}
        bank_data = data.get(self._spec.bank, {})
        rates: list[dict[str, Any]] = bank_data.get("rates") or []
        match = _rate_lookup(rates, self._spec.channel, self._spec.currency)
        bank_has_data = bool(bank_data.get("available"))

        if not bank_has_data or match is None:
            self._attr_available = False
            self._attr_native_value = None
            self._attr_extra_state_attributes = {}
            self._write_state_if_ready()
            return

        if self._spec.side == "buy":
            value = match.get("buy")
            counterpart = match.get("sell")
            counterpart_key = "sell"
        elif self._spec.side == "sell":
            value = match.get("sell")
            counterpart = match.get("buy")
            counterpart_key = "buy"
        else:
            value = match.get("buy")
            counterpart = None
            counterpart_key = None

        if value is None:
            self._attr_available = False
            self._attr_native_value = None
            self._attr_extra_state_attributes = {}
            self._write_state_if_ready()
            return

        self._attr_available = True
        self._attr_native_value = float(value)
        attrs: dict[str, Any] = {
            "currency": match.get("currency"),
            "channel": match.get("channel"),
            "source": match.get("source"),
            "unit": f"UAH/{match.get('currency')}",
        }
        if match.get("rate_date"):
            attrs["rate_date"] = match["rate_date"]
        if match.get("trend"):
            attrs["trend"] = match["trend"]
        if bank_data.get("stale"):
            attrs["stale"] = True
        if counterpart is not None and counterpart_key:
            attrs[counterpart_key] = float(counterpart)
        self._attr_extra_state_attributes = attrs
        self._write_state_if_ready()

    @callback
    def _write_state_if_ready(self) -> None:
        """Write state only after the entity is registered with Home Assistant."""
        if self.hass is not None:
            self.async_write_ha_state()