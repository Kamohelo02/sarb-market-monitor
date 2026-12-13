"""Turn raw SARB timeseries rows into clean Observation objects."""

from __future__ import annotations

import logging
from collections.abc import Iterable, Mapping
from datetime import date
from typing import Any

from sarb_market_monitor.monitor.models import Observation

logger = logging.getLogger(__name__)


def parse_period(period: str) -> date:
    """Convert '2026-12-11T00:00:00' to date(2026, 12, 11). Only the date part is used."""
    return date.fromisoformat(period[:10])


def to_observations(indicator: str, rows: Iterable[Mapping[str, Any]]) -> list[Observation]:
    """Convert SARB rows to Observations for one indicator, oldest first.

    - Rows with no value or an unreadable date are skipped (and counted in a warning).
    - If two rows share a date, the last one wins.
    - The indicator name comes from the caller (our watchlist), not from the payload,
      because some SARB rows omit the series name.
    """
    by_date: dict[date, Observation] = {}
    skipped = 0
    for row in rows:
        value, period = row.get("Value"), row.get("Period")
        if value is None or not period:
            skipped += 1
            continue
        try:
            obs_date = parse_period(period)
            by_date[obs_date] = Observation(indicator, obs_date, float(value))
        except (ValueError, TypeError):
            skipped += 1
    if skipped:
        logger.warning("%s: skipped %d unusable row(s)", indicator, skipped)
    return sorted(by_date.values(), key=lambda o: o.obs_date)
