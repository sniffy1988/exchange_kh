"""Shared data models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ExchangeRate:
    """A single exchange rate row from a bank."""

    bank: str
    channel: str
    currency: str
    buy: float | None
    sell: float | None
    trend: str | None = None
    rate_date: str | None = None
    source: str = ""