"""Decide which date range to request from SARB on each run (incremental loading)."""

from __future__ import annotations

from datetime import date, timedelta


def plan_window(
    watermark: date | None,
    today: date,
    *,
    backfill_days: int = 120,
    lookback_days: int = 3,
) -> tuple[date, date]:
    """Return the (start, end) dates to request, both inclusive.

    watermark      latest date already stored for this indicator, or None on the first run.
    backfill_days  how far back to go on the very first run, so rules have history.
    lookback_days  how far BEFORE the watermark to re-request on later runs. The overlap
                   catches late or revised values; it is safe because writes are upserts
                   keyed on (indicator, date), so re-fetched days never create duplicates.
    """
    if backfill_days < 0 or lookback_days < 0:
        raise ValueError("backfill_days and lookback_days must be zero or positive")

    if watermark is None:
        start = today - timedelta(days=backfill_days)
    else:
        start = watermark - timedelta(days=lookback_days)

    # A watermark in the future (bad data) must never produce an inverted range.
    return min(start, today), today
