"""Monitoring job: evaluate watchlist -> drop already-sent alerts -> notify -> record."""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence
from datetime import date

from sarb_market_monitor.monitor.alerting import AlertStore, Notifier
from sarb_market_monitor.monitor.digest import format_digest
from sarb_market_monitor.monitor.models import SEVERITY_RANK, Alert, Observation
from sarb_market_monitor.monitor.rules import evaluate
from sarb_market_monitor.monitor.watchlist import WatchItem

logger = logging.getLogger(__name__)


def run_monitor(
    watchlist: Sequence[WatchItem],
    series_by_indicator: Mapping[str, Sequence[Observation]],
    store: AlertStore,
    notifier: Notifier,
    *,
    since: date | None = None,
    min_severity: str = "warning",
    digest: bool = False,
) -> list[Alert]:
    """Return the NEW alerts raised (and delivered) on this run.

    since         only consider observations dated after this day, so a first run does not
                  replay months of history as notifications.
    min_severity  alerts below this level (info < warning < critical) are not delivered.
    digest        send ONE grouped message for all new alerts instead of one message each.
                  Alerts are recorded as sent only if that message was delivered.
    """
    if min_severity not in SEVERITY_RANK:
        raise ValueError(f"min_severity must be one of {sorted(SEVERITY_RANK)}")
    threshold = SEVERITY_RANK[min_severity]

    already_sent = store.seen_keys()
    new_alerts: list[Alert] = []
    below_threshold = 0
    for item in watchlist:
        series = series_by_indicator.get(item.name)
        if not series:
            logger.warning("No observations for %s; skipping", item.name)
            continue
        for alert in evaluate(series, item.rules, since=since):
            if SEVERITY_RANK[alert.severity] < threshold:
                below_threshold += 1
            elif alert.dedupe_key not in already_sent:
                new_alerts.append(alert)
                already_sent.add(alert.dedupe_key)
    if below_threshold:
        logger.info("%d alert(s) below '%s' were not delivered", below_threshold, min_severity)

    delivered: list[Alert] = []
    if digest and new_alerts:
        try:
            notifier.send_text(format_digest(new_alerts))
            delivered = list(new_alerts)
        except Exception:  # noqa: BLE001 - nothing is recorded, so the next run retries
            logger.exception("Failed to deliver digest; will retry next run")
    else:
        for alert in new_alerts:
            try:
                notifier.send(alert)
                delivered.append(alert)
            except Exception:  # noqa: BLE001 - one failed delivery must not stop the rest
                logger.exception("Failed to deliver %s; will retry next run", alert.dedupe_key)
    store.add(delivered)  # only record what was actually delivered
    return delivered
