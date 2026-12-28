"""FlareSolverr HTTP API client."""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from aiohttp import ClientSession

_LOGGER = logging.getLogger(__name__)

DEFAULT_MAX_TIMEOUT_MS = 120_000
_UNEX_RATE_MARKER = "new CurrencyCalculator("


def normalize_api_url(url: str) -> str:
    """Ensure the URL points at the FlareSolverr /v1 endpoint."""
    cleaned = url.strip().rstrip("/")
    if cleaned.endswith("/v1"):
        return cleaned
    return f"{cleaned}/v1"


async def async_fetch_html(
    session: ClientSession,
    api_url: str,
    page_url: str,
    *,
    max_timeout_ms: int = DEFAULT_MAX_TIMEOUT_MS,
    wait_in_seconds: int = 2,
) -> str:
    """Fetch page HTML through FlareSolverr."""
    endpoint = normalize_api_url(api_url)
    payload: dict[str, Any] = {
        "cmd": "request.get",
        "url": page_url,
        "maxTimeout": max_timeout_ms,
        "waitInSeconds": wait_in_seconds,
        "disableMedia": True,
    }
    http_timeout = max_timeout_ms / 1000 + 60
    _LOGGER.debug("FlareSolverr GET %s via %s", page_url, endpoint)
    async with session.post(
        endpoint,
        json=payload,
        headers={"Content-Type": "application/json"},
        timeout=http_timeout,
    ) as response:
        response.raise_for_status()
        data = await response.json()

    if data.get("status") != "ok":
        message = data.get("message") or data
        raise ValueError(f"FlareSolverr error: {message}")

    solution = data.get("solution") or {}
    html = solution.get("response") or ""
    if not html:
        raise ValueError("FlareSolverr returned empty page content")

    page_status = solution.get("status")
    if isinstance(page_status, int) and page_status >= 400:
        raise ValueError(f"FlareSolverr upstream HTTP {page_status}")

    if _UNEX_RATE_MARKER not in html:
        raise ValueError("FlareSolverr page does not contain Unex rate data")

    return html