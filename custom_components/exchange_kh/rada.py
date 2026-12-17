"""Rada Bank rate fetching and parsing."""

from __future__ import annotations

import logging
import re
from html import unescape

from typing import TYPE_CHECKING

from .const import DEFAULT_REQUEST_HEADERS, RADABANK_ENDPOINTS

if TYPE_CHECKING:
    from aiohttp import ClientSession
from .models import ExchangeRate

_LOGGER = logging.getLogger(__name__)

_TITLE_IN_ROW = re.compile(
    r"<tr>\s*<td[^>]*>.*?title=\"([^\"]+)\".*?</td>\s*"
    r"(?P<cells>(?:<th[^>]*>[^<]*</th>\s*)+)",
    re.DOTALL | re.IGNORECASE,
)
_TH_VALUE = re.compile(r"<th[^>]*>([^<]*)</th>", re.IGNORECASE)


def _parse_rate_value(text: str | None) -> float | None:
    if text is None:
        return None
    cleaned = unescape(text).strip().replace(",", ".")
    if not cleaned or cleaned == "0":
        return None
    try:
        return float(cleaned)
    except ValueError:
        return None


def _normalize_currency(title: str, html_chunk: str) -> str:
    title = title.lower()
    if title == "eurusd" or "EUR/USD" in html_chunk:
        return "EUR/USD"
    return title.upper()


def parse_rada_buy_sell_table(html: str, *, channel: str, source: str) -> list[ExchangeRate]:
    """Parse a Rada table with buy and sell columns."""
    rates: list[ExchangeRate] = []
    for match in _TITLE_IN_ROW.finditer(html):
        title = match.group(1)
        currency = _normalize_currency(title, match.group(0))
        values = [_parse_rate_value(m.group(1)) for m in _TH_VALUE.finditer(match.group("cells"))]
        buy = values[0] if len(values) > 0 else None
        sell = values[1] if len(values) > 1 else None
        if buy is None and sell is None:
            continue
        rates.append(
            ExchangeRate(
                bank="rada",
                channel=channel,
                currency=currency,
                buy=buy,
                sell=sell,
                source=source,
            )
        )
    return rates


def parse_rada_nbu_table(html: str, *, source: str) -> list[ExchangeRate]:
    """Parse NBU official rates (single value per currency)."""
    rates: list[ExchangeRate] = []
    for match in _TITLE_IN_ROW.finditer(html):
        currency = _normalize_currency(match.group(1), match.group(0))
        values = [_parse_rate_value(m.group(1)) for m in _TH_VALUE.finditer(match.group("cells"))]
        rate = values[0] if values else None
        if rate is None:
            continue
        rates.append(
            ExchangeRate(
                bank="rada",
                channel="nbu",
                currency=currency,
                buy=rate,
                sell=None,
                source=source,
            )
        )
    return rates


def parse_rada_html(channel: str, html: str) -> list[ExchangeRate]:
    """Parse one Rada endpoint response."""
    source = RADABANK_ENDPOINTS[channel]
    if channel == "nbu":
        return parse_rada_nbu_table(html, source=source)
    return parse_rada_buy_sell_table(html, channel=channel, source=source)


async def async_fetch_rada_rates(session: "ClientSession") -> list[ExchangeRate]:
    """Download and parse all Rada fiat rate tables."""
    headers = {
        **DEFAULT_REQUEST_HEADERS,
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.radabank.com.ua/",
    }
    rates: list[ExchangeRate] = []
    for channel in RADABANK_ENDPOINTS:
        url = RADABANK_ENDPOINTS[channel]
        async with session.get(url, headers=headers, timeout=30) as response:
            response.raise_for_status()
            html = await response.text()
        parsed = parse_rada_html(channel, html)
        rates.extend(parsed)
    if not rates:
        raise ValueError("No Rada rates parsed")
    return rates