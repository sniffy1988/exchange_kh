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
CONF_FLARESOLVERR_URL = "flaresolverr_url"
DEFAULT_SCAN_INTERVAL = 60

# Example for Docker FlareSolverr on the LAN (set in integration options).
FLARESOLVERR_URL_EXAMPLE = "http://10.10.20.22:8191"

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

DEFAULT_REQUEST_HEADERS = {
    "User-Agent": USER_AGENT,
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "uk-UA,uk;q=0.9,en-US;q=0.8,en;q=0.7",
}