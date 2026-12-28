# Kharkiv Exchange Rates

Home Assistant custom integration for cash and card exchange rates from **Unex Bank** (Kharkiv) and **Rada Bank** (head office rates published on [radabank.com.ua](https://www.radabank.com.ua/)).

Rates are refreshed **every hour** by default (configurable in integration options).

## Install with HACS

1. Install [HACS](https://hacs.xyz/) in Home Assistant.
2. Add this repository as a custom integration:

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=sniffy1988&repository=exchange_kh&category=integration)

3. Install **Kharkiv Exchange Rates** from HACS and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration** and search for **Kharkiv Exchange Rates**.

Use the latest release tag (for example `v1.0.0`) when HACS asks for a version.

## Manual install

Copy the folder `custom_components/exchange_kh` into your Home Assistant `config/custom_components/` directory and restart.

## Sensors

Two devices are created:

- **Unex Bank** — Kharkiv branch cash USD/EUR, nationwide app rates, card USD rate
- **Rada Bank** — cash, RB24, card, NBU, and conversion tables from the website

Rada rates are labeled for the bank’s head office (Dnipro). Branch rates may differ; the site does not publish a separate Kharkiv table.

**Unex Bank** is behind Cloudflare. Use **[FlareSolverr](https://github.com/FlareSolverr/FlareSolverr)**:

1. Run FlareSolverr (port **8191**), e.g. `http://10.10.20.22:8191`.
2. **Settings → Devices & services → Kharkiv Exchange Rates → Configure**.
3. Set **FlareSolverr API URL** to `http://10.10.20.22:8191` (with or without `/v1` — both work).
4. Reload the integration or run action **`exchange_kh.refresh`**.

The first Unex fetch can take up to ~2 minutes while FlareSolverr solves the challenge.

To force an update: **Developer Tools → Actions** → `exchange_kh.refresh`.

## Configuration

No API keys are required. After setup, open **Configure** on the integration to change how often rates are fetched (default **60 minutes**).

## Development

```bash
pytest tests/
```

## License

MIT