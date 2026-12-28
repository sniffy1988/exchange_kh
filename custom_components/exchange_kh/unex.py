"""Unex Bank rate fetching and parsing."""

from __future__ import annotations

import json
import logging
from typing import Any

from typing import TYPE_CHECKING

from .const import DEFAULT_REQUEST_HEADERS, KHARKIV_CITY_NAME, UNEX_RATES_URL
from .flaresolverr import async_fetch_html as async_flaresolverr_fetch_html

if TYPE_CHECKING:
    from aiohttp import ClientSession
from .models import ExchangeRate

_LOGGER = logging.getLogger(__name__)

_CURRENCY_CALC_MARKER = "new CurrencyCalculator("


def extract_currency_calculator_payloads(html: str) -> list[dict[str, Any]]:
    """Return JSON objects passed to CurrencyCalculator on the rates page."""
    payloads: list[dict[str, Any]] = []
    pos = 0
    while True:
        start = html.find(_CURRENCY_CALC_MARKER, pos)
        if start < 0:
            break
        json_start = html.find("{", start)
        if json_start < 0:
            break
        depth = 0
        end = -1
        for index in range(json_start, len(html)):
            char = html[index]
            if char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    end = index
                    break
        if end < 0:
            break
        payloads.append(json.loads(html[json_start : end + 1]))
        pos = end + 1
    return payloads


def _parse_rate_value(value: Any) -> float | None:
    if value is None:
        return None
    text = str(value).strip().replace(",", ".")
    if not text or text == "0":
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _rows_from_records(
    records: list[dict[str, Any]],
    *,
    bank: str,
    channel: str,
    source: str,
) -> list[ExchangeRate]:
    rates: list[ExchangeRate] = []
    for record in records:
        currency = record.get("ccy")
        if not currency:
            continue
        rates.append(
            ExchangeRate(
                bank=bank,
                channel=channel,
                currency=str(currency).upper(),
                buy=_parse_rate_value(record.get("bye")),
                sell=_parse_rate_value(record.get("sale")),
                trend=record.get("trend"),
                rate_date=record.get("kurs_date"),
                source=source,
            )
        )
    return rates


def _find_kharkiv_cash_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    for rows in payload.values():
        if not isinstance(rows, list) or not rows:
            continue
        if not isinstance(rows[0], dict) or rows[0].get("cur_type") != "cash":
            continue
        kh_rows = [
            row
            for row in rows
            if (row.get("city") or {}).get("title") == KHARKIV_CITY_NAME
        ]
        if kh_rows:
            return kh_rows
    return []


def parse_unex_html(html: str) -> list[ExchangeRate]:
    """Parse embedded calculator data from the Unex rates page."""
    rates: list[ExchangeRate] = []
    for payload in extract_currency_calculator_payloads(html):
        if "non-cash" in payload:
            records = payload.get("non-cash")
            if isinstance(records, list):
                rates.extend(
                    _rows_from_records(
                        records,
                        bank="unex",
                        channel="app",
                        source=UNEX_RATES_URL,
                    )
                )
            continue
        if "card" in payload:
            records = payload.get("card")
            if isinstance(records, list):
                rates.extend(
                    _rows_from_records(
                        records,
                        bank="unex",
                        channel="card",
                        source=UNEX_RATES_URL,
                    )
                )
            continue

        kh_rows = _find_kharkiv_cash_rows(payload)
        if kh_rows:
            rates.extend(
                _rows_from_records(
                    kh_rows,
                    bank="unex",
                    channel="cash_kharkiv",
                    source=UNEX_RATES_URL,
                )
            )
    return rates


async def async_fetch_unex_rates(
    session: "ClientSession", flaresolverr_url: str | None = None
) -> list[ExchangeRate]:
    """Download and parse Unex exchange rates."""
    html: str
    if flaresolverr_url:
        _LOGGER.debug("Fetching Unex via FlareSolverr at %s", flaresolverr_url)
        html = await async_flaresolverr_fetch_html(
            session, flaresolverr_url, UNEX_RATES_URL
        )
    else:
        async with session.get(
            UNEX_RATES_URL, headers=DEFAULT_REQUEST_HEADERS, timeout=30
        ) as response:
            response.raise_for_status()
            html = await response.text()
    rates = parse_unex_html(html)
    if not rates:
        raise ValueError("No Unex rates parsed from page")
    return rates