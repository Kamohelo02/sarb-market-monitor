"""Thin, reusable client for the SARB web API.

Docs / endpoint list: https://custom.resbank.co.za/SarbWebApi/Help
"""

from __future__ import annotations

import logging
from datetime import date
from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)


def build_session(retries: int = 3, backoff: float = 1.0) -> requests.Session:
    """Session with retry/backoff on transient errors."""
    retry = Retry(
        total=retries,
        backoff_factor=backoff,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET",),
    )
    session = requests.Session()
    session.mount("https://", HTTPAdapter(max_retries=retry))
    session.headers.update({"Accept": "application/json"})
    return session


class SarbClient:
    def __init__(
        self,
        base_url: str,
        timeout: int = 60,
        session: requests.Session | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = session or build_session()

    def get_json(self, path: str) -> Any:
        url = f"{self.base_url}/{path.lstrip('/')}"
        logger.info("GET %s", url)
        response = self.session.get(url, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def home_page_rates(self) -> Any:
        return self.get_json("WebIndicators/HomePageRates")

    def fx_daily_history(self) -> Any:
        return self.get_json("WebIndicators/HistoricalExchangeRatesDaily")

    def timeseries(self, code: str, start: date, end: date) -> Any:
        """Observations for one timeseries code between two dates (inclusive).

        The date format (ISO yyyy-mm-dd) should be confirmed against a live response.
        """
        path = (
            f"WebIndicators/Shared/GetTimeseriesObservations/"
            f"{code}/{start.isoformat()}/{end.isoformat()}"
        )
        return self.get_json(path)
