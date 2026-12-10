"""Mutual-fund NAV fetcher (AMFI data via free mirror).

Source: AMFI daily NAV (api.mfapi.in mirror). Returns the latest
declared NAV for a scheme. Scheme codes are integers (e.g. 146826
for Parag Parikh Flexi).
"""

from __future__ import annotations

import requests

from finance_mcp.cache import TTLCache

_NAV_URL = "https://api.mfapi.in/mf/{code}"
_HEADERS = {"User-Agent": "finance-mcp/0.1.0"}


def fetch_nav(scheme_code: int, cache: TTLCache | None = None) -> tuple[float, str, bool]:
    """Return ``(nav, source, fresh)`` for a scheme.

    Checks *cache* first; on miss/stale calls the AMFI endpoint and
    stores the result.
    """
    key = f"nav:{scheme_code}"
    if cache is not None:
        entry = cache.get("nav", str(scheme_code))
        if entry is not None and not entry.stale and not entry.empty:
            return float(entry.value), entry.data_source, True

    r = requests.get(_NAV_URL.format(code=scheme_code), headers=_HEADERS, timeout=20)
    if r.status_code != 200:
        if cache is not None:
            cache.put_empty("nav", str(scheme_code))
        raise ConnectionError(f"AMFETNAV unavailable for scheme {scheme_code} (HTTP {r.status_code})")

    data = r.json()
    if "data" not in data or len(data["data"]) == 0:
        if cache is not None:
            cache.put_empty("nav", str(scheme_code))
        raise ValueError(f"no NAV data for scheme {scheme_code}")

    # mfapi.in returns data newest-first, so [0] is the latest NAV.
    latest = data["data"][0]
    nav = float(latest["nav"])
    if cache is not None:
        cache.put("nav", str(scheme_code), nav, data_source="amfi")
    return nav, "amfi", True
