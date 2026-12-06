"""Network endpoint policy.

Some popular F1/weather endpoints are free *only* for non-commercial use.
They are listed here solely so they can be **blocked**; the package never calls
them. Every outbound request goes through ``assert_endpoint_allowed``.

To use a host on this list anyway (e.g. a personal research notebook), set
``PITWALL_ALLOW_NONCOMMERCIAL_ENDPOINTS=1``. Data fetched that way must be
tagged non-commercial by the adapter that fetched it.
"""

from __future__ import annotations

import os
from urllib.parse import urlparse

#: host -> reason. Hosts are matched exactly or as a parent domain suffix.
NONCOMMERCIAL_HOSTS: dict[str, str] = {
    "api.open-meteo.com": "Open-Meteo free tier is non-commercial; use a paid customer-* host with an API key",
    "archive-api.open-meteo.com": "Open-Meteo free archive is non-commercial",
    "historical-forecast-api.open-meteo.com": "Open-Meteo free tier is non-commercial",
    "ensemble-api.open-meteo.com": "Open-Meteo free tier is non-commercial",
    "api.openf1.org": "OpenF1 public API is for personal/non-commercial use",
}


class BlockedEndpoint(PermissionError):
    pass


def is_blocked(url: str) -> str | None:
    host = (urlparse(url).hostname or "").lower()
    for blocked, reason in NONCOMMERCIAL_HOSTS.items():
        if host == blocked or host.endswith("." + blocked):
            return reason
    return None


def assert_endpoint_allowed(url: str) -> None:
    reason = is_blocked(url)
    if reason and os.environ.get("PITWALL_ALLOW_NONCOMMERCIAL_ENDPOINTS") != "1":
        raise BlockedEndpoint(f"{url}: {reason}")
