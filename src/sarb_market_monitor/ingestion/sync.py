"""Sync job: fetch only the new days from SARB for each watchlist item and store them."""

from __future__ import annotations

import logging
from collections.abc import Iterable
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

from sarb_market_monitor.clients.sarb import SarbClient
from sarb_market_monitor.ingestion.bronze import write_raw_json
from sarb_market_monitor.ingestion.watermark import plan_window
from sarb_market_monitor.monitor.watchlist import WatchItem
from sarb_market_monitor.storage.observation_store import SqliteObservationStore
from sarb_market_monitor.transform.observations import to_observations

logger = logging.getLogger(__name__)


@dataclass
class SyncReport:
    """What a sync run did: rows written per indicator, and which indicators failed."""

    written: dict[str, int] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return not self.failed


def sync_indicator(
    item: WatchItem,
    client: SarbClient,
    store: SqliteObservationStore,
    today: date,
    bronze_path: Path | None = None,
) -> int:
    """Fetch new days for one indicator and upsert them. Returns rows written."""
    if not item.timeseries_code:
        logger.warning("%s has no timeseries_code; skipping", item.name)
        return 0

    watermark = store.latest_date(item.name)
    start, end = plan_window(watermark, today)
    logger.info("%s: requesting %s to %s (watermark %s)", item.name, start, end, watermark)

    rows = client.timeseries(item.timeseries_code, start, end)
    if bronze_path is not None:  # keep the raw response before we transform it
        write_raw_json(
            rows,
            source="sarb",
            dataset=f"timeseries_{item.timeseries_code}",
            base_path=bronze_path,
        )
    return store.upsert(to_observations(item.name, rows))


def sync_all(
    watchlist: Iterable[WatchItem],
    client: SarbClient,
    store: SqliteObservationStore,
    today: date,
    bronze_path: Path | None = None,
) -> SyncReport:
    """Sync every watchlist item. One failing indicator never stops the others."""
    report = SyncReport()
    for item in watchlist:
        try:
            report.written[item.name] = sync_indicator(item, client, store, today, bronze_path)
        except Exception as exc:  # noqa: BLE001 - isolate failures per indicator
            logger.exception("Sync failed for %s", item.name)
            report.failed[item.name] = str(exc)
    return report
