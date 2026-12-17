"""Constants for the Kharkiv exchange rates integration."""

DOMAIN = "exchange_kh"

UNEX_RATES_URL = "https://unexbank.ua/privatnim-osobam/kursi-valyut"
RADABANK_BASE = "https://www.radabank.com.ua/services/currency-rates"

RADABANK_ENDPOINTS = {
    "cash": f"{RADABANK_BASE}/rateBank",
    "rb24": f"{RADABANK_BASE}/rateRB24",
    "card": f"{RADABANK_BASE}/rateCard",
    "nbu": f"{RADABANK_BASE}/rateNBU",
    "conv": f"{RADABANK_BASE}/rateConv",
}

KHARKIV_CITY_NAME = "Харків"

CONF_SCAN_INTERVAL = "scan_interval"
DEFAULT_SCAN_INTERVAL = 60

USER_AGENT = (
    "Mozilla/5.0 (compatible; HomeAssistant-ExchangeKH/1.0; +https://github.com/sniffy1988/exchange_kh)"
)