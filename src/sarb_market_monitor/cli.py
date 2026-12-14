"""Command-line entry point: `python -m sarb_market_monitor <command>`."""

from __future__ import annotations

import argparse
import logging
import os
from collections.abc import Sequence
from datetime import date, timedelta

from sarb_market_monitor.clients.sarb import SarbClient
from sarb_market_monitor.config import Settings, load_settings
from sarb_market_monitor.ingestion.sync import sync_all
from sarb_market_monitor.logging_setup import configure_logging
from sarb_market_monitor.monitor.alerting import (
    ConsoleNotifier,
    FileAlertStore,
    MemoryAlertStore,
    Notifier,
    WebhookNotifier,
)
from sarb_market_monitor.monitor.backtest import backtest, format_backtest
from sarb_market_monitor.monitor.job import run_monitor as deliver_alerts
from sarb_market_monitor.monitor.watchlist import load_watchlist
from sarb_market_monitor.secrets import MissingSecretError, get_secret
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


def build_webhook_notifier(settings: Settings) -> WebhookNotifier | None:
    """The webhook notifier built from the ALERT_WEBHOOK_URL secret, or None if it is not set."""
    try:
        url = get_secret("ALERT_WEBHOOK_URL", key_vault_url=settings.key_vault_url)
    except MissingSecretError:
        logger.error(
            "ALERT_WEBHOOK_URL is not set. Add it to .env (local) or Key Vault "
            "(Fabric), or use --dry-run."
        )
        return None
    return WebhookNotifier(url, payload_key=os.getenv("ALERT_PAYLOAD_KEY", "text"))


def run_monitor(
    settings: Settings,
    notifier: Notifier | None = None,
    today: date | None = None,
    days: int = 3,
    dry_run: bool = False,
    digest: bool = False,
) -> int:
    """Evaluate the alert rules on stored data and deliver new warning/critical alerts."""
    watchlist = load_watchlist(settings.watchlist_path)
    today = today or date.today()
    with SqliteObservationStore(settings.store_path) as store:
        series = {item.name: store.load(item.name) for item in watchlist}

    if dry_run:
        notifier, alert_store = ConsoleNotifier(), MemoryAlertStore()
    else:
        alert_store = FileAlertStore(settings.store_path.parent / "alerts_sent.jsonl")
        if notifier is None:
            notifier = build_webhook_notifier(settings)
            if notifier is None:
                return 2

    delivered = deliver_alerts(
        watchlist,
        series,
        alert_store,
        notifier,
        since=today - timedelta(days=days),
        digest=digest,
    )
    logger.info("%d alert(s) %s", len(delivered), "printed (dry run)" if dry_run else "delivered")
    return 0


def run_test_webhook(settings: Settings, notifier: Notifier | None = None) -> int:
    """Send one clearly labelled message to check the webhook is set up correctly."""
    notifier = notifier or build_webhook_notifier(settings)
    if notifier is None:
        return 2
    try:
        notifier.send_text(
            "SARB market monitor: test message. If you can read this, delivery works."
        )
    except Exception as exc:  # noqa: BLE001 - report any delivery problem as a failed test
        logger.error("Test message failed: %s", exc)
        return 1
    logger.info("Test message sent")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="sarb-monitor")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("sync", help="Fetch new SARB observations into the local store")
    commands.add_parser("backtest", help="Show how often each alert rule would have fired")
    commands.add_parser("test-webhook", help="Send one test message to the alert webhook")
    monitor = commands.add_parser("monitor", help="Evaluate alert rules and deliver new alerts")
    monitor.add_argument("--days", type=int, default=3, help="Only alert on the last N days")
    monitor.add_argument(
        "--dry-run", action="store_true", help="Print alerts instead of sending; records nothing"
    )
    monitor.add_argument(
        "--per-alert", action="store_true", help="Send one message per alert, not one digest"
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    settings = load_settings()
    configure_logging(settings.log_level)
    if args.command == "sync":
        return run_sync(settings)
    if args.command == "backtest":
        return run_backtest(settings)
    if args.command == "test-webhook":
        return run_test_webhook(settings)
    if args.command == "monitor":
        return run_monitor(
            settings, days=args.days, dry_run=args.dry_run, digest=not args.per_alert
        )
    return 2  # pragma: no cover - argparse already rejects unknown commands
