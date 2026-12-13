"""Command-line entry point: `python -m sarb_market_monitor sync`."""

from __future__ import annotations

import argparse
import logging
from collections.abc import Sequence
from datetime import date

from sarb_market_monitor.clients.sarb import SarbClient
from sarb_market_monitor.config import Settings, load_settings
from sarb_market_monitor.ingestion.sync import sync_all
from sarb_market_monitor.logging_setup import configure_logging
from sarb_market_monitor.monitor.backtest import backtest, format_backtest
from sarb_market_monitor.monitor.watchlist import load_watchlist
from sarb_market_monitor.storage.observation_store import SqliteObservationStore

logger = logging.getLogger(__name__)


def run_sync(
    settings: Settings, client: SarbClient | None = None, today: date | None = None
) -> int:
    """Fetch new SARB observations into the local store. Returns a process exit code."""
    watchlist = load_watchlist(settings.watchlist_path)
    client = client or SarbClient(settings.sarb_base_url, settings.http_timeout_seconds)
    today = today or date.today()

    with SqliteObservationStore(settings.store_path) as store:
        report = sync_all(watchlist, client, store, today, settings.bronze_path)

    for name, count in report.written.items():
        logger.info("%s: %d row(s) written", name, count)
    for name, error in report.failed.items():
        logger.error("%s: FAILED - %s", name, error)
    return 0 if report.ok else 1


def run_backtest(settings: Settings) -> int:
    """Print how often each watchlist rule would have fired on the stored history."""
    watchlist = load_watchlist(settings.watchlist_path)
    rows = []
    with SqliteObservationStore(settings.store_path) as store:
        for item in watchlist:
            rows.extend(backtest(item.name, store.load(item.name), item.rules))
    print(format_backtest(rows))
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sarb-monitor")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sync", help="Fetch new SARB observations into the local store")
    commands.add_parser("backtest", help="Show how often each alert rule would have fired")
    args = parser.parse_args(argv)

    settings = load_settings()
    configure_logging(settings.log_level)
    if args.command == "sync":
        return run_sync(settings)
    if args.command == "backtest":
        return run_backtest(settings)
    return 2  # pragma: no cover - argparse already rejects unknown commands
