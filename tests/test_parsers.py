"""Parser unit tests using saved bank HTML fixtures."""

from __future__ import annotations

import importlib.util
import sys
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_PKG_DIR = ROOT / "custom_components" / "exchange_kh"


def _load_parser_modules() -> None:
    """Load parser modules without importing Home Assistant."""
    pkg = types.ModuleType("exchange_kh")
    pkg.__path__ = [str(_PKG_DIR)]  # type: ignore[attr-defined]
    sys.modules["exchange_kh"] = pkg
    for name in ("const", "models", "unex", "rada"):
        path = _PKG_DIR / f"{name}.py"
        spec = importlib.util.spec_from_file_location(f"exchange_kh.{name}", path)
        assert spec and spec.loader
        module = importlib.util.module_from_spec(spec)
        sys.modules[f"exchange_kh.{name}"] = module
        spec.loader.exec_module(module)


_load_parser_modules()
from exchange_kh.rada import parse_rada_html  # noqa: E402
from exchange_kh.unex import parse_unex_html  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def test_parse_unex_kharkiv_and_channels() -> None:
    html = (FIXTURES / "unex_kursi.html").read_text(encoding="utf-8")
    rates = parse_unex_html(html)
    assert rates

    kh_usd = next(
        r
        for r in rates
        if r.channel == "cash_kharkiv" and r.currency == "USD"
    )
    assert kh_usd.buy == 44.95
    assert kh_usd.sell == 45.61
    assert kh_usd.trend == "equals"

    app_usd = next(r for r in rates if r.channel == "app" and r.currency == "USD")
    assert app_usd.buy == 45.0
    assert app_usd.sell == 45.51

    card_usd = next(r for r in rates if r.channel == "card" and r.currency == "USD")
    assert card_usd.buy == 45.85
    assert card_usd.sell == 45.85


def test_parse_rada_tables() -> None:
    cash_html = (FIXTURES / "rada_rateBank.html").read_text(encoding="utf-8")
    cash = parse_rada_html("cash", cash_html)
    usd = next(r for r in cash if r.currency == "USD")
    assert usd.buy == 45.0
    assert usd.sell == 45.6

    nbu_html = (FIXTURES / "rada_rateNBU.html").read_text(encoding="utf-8")
    nbu = parse_rada_html("nbu", nbu_html)
    nbu_usd = next(r for r in nbu if r.currency == "USD")
    assert nbu_usd.buy == 45.33
    assert nbu_usd.sell is None

    card_html = (FIXTURES / "rada_rateCard.html").read_text(encoding="utf-8")
    card = parse_rada_html("card", card_html)
    eur = next(r for r in card if r.currency == "EUR")
    assert eur.buy == 48.4
    assert eur.sell is None

    conv_html = (FIXTURES / "rada_rateConv.html").read_text(encoding="utf-8")
    conv = parse_rada_html("conv", conv_html)
    assert conv == []