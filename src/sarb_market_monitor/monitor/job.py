"""Monitoring job: evaluate watchlist -> drop already-sent alerts -> notify -> record."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence

from sarb_market_monitor.monitor.alerting import FileAlertStore, Notifier
from sarb_market_monitor.monitor.models import Alert, Observation
from sarb_market_monitor.monitor.rules import evaluate
from sarb_market_monitor.monitor.watchlist import WatchItem

logger = logging.getLogger(__name__)


def run_monitor(
    watchlist: Sequence[WatchItem],
    series_by_indicator: Mapping[str, Sequence[Observation]],
    store: FileAlertStore,
    notifier: Notifier,
) -> list[Alert]:
    """Return the NEW alerts raised (and delivered) on this run."""
    already_sent = store.seen_keys()
    new_alerts: list[Alert] = []
    for item in watchlist:
        series = series_by_indicator.get(item.name)
        if not series:
            logger.warning("No observations for %s; skipping", item.name)
            continue
        for alert in evaluate(series, item.rules):
            if alert.dedupe_key not in already_sent:
                new_alerts.append(alert)
                already_sent.add(alert.dedupe_key)

    delivered: list[Alert] = []
    for alert in new_alerts:
        try:
            notifier.send(alert)
            delivered.append(alert)
        except Exception:  # noqa: BLE001 - one failed delivery must not stop the rest
            logger.exception("Failed to deliver %s; will retry next run", alert.dedupe_key)
    store.add(delivered)  # only record what was actually delivered
    return delivered
