"""Orchestrates SARB extraction -> bronze. Called by a thin Fabric notebook or the CLI."""

from __future__ import annotations

import logging
from pathlib import Path

from sarb_market_monitor.clients.sarb import SarbClient
from sarb_market_monitor.config import Settings, load_settings
from sarb_market_monitor.ingestion.bronze import write_raw_json
from sarb_market_monitor.logging_setup import configure_logging

logger = logging.getLogger(__name__)


def run(settings: Settings | None = None, client: SarbClient | None = None) -> list[Path]:
    """Fetch the SARB datasets we track and land them in bronze. Returns written paths."""
    settings = settings or load_settings()
    configure_logging(settings.log_level)
    client = client or SarbClient(settings.sarb_base_url, settings.http_timeout_seconds)

    datasets = {
        "home_page_rates": client.home_page_rates,
        "fx_daily_history": client.fx_daily_history,
    }
    written: list[Path] = []
    for name, fetch in datasets.items():
        payload = fetch()
        path = write_raw_json(payload, source="sarb", dataset=name, base_path=settings.bronze_path)
        logger.info("Wrote %s", path)
        written.append(path)
    return written


if __name__ == "__main__":
    run()
