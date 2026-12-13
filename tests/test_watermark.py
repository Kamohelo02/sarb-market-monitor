from datetime import date

import pytest

from sarb_market_monitor.ingestion.watermark import plan_window

TODAY = date(2026, 12, 13)


def test_first_run_backfills_the_default_history():
    assert plan_window(None, TODAY) == (date(2026, 8, 15), TODAY)


def test_later_runs_start_a_few_days_before_the_watermark():
    assert plan_window(date(2026, 12, 11), TODAY) == (date(2026, 12, 8), TODAY)


def test_up_to_date_watermark_still_rechecks_the_lookback_window():
    assert plan_window(TODAY, TODAY) == (date(2026, 12, 10), TODAY)


def test_future_watermark_never_gives_an_inverted_range():
    start, end = plan_window(date(2027, 1, 1), TODAY)
    assert start <= end == TODAY


def test_custom_windows_and_validation():
    assert plan_window(None, TODAY, backfill_days=10) == (date(2026, 12, 3), TODAY)
    assert plan_window(date(2026, 12, 11), TODAY, lookback_days=0) == (date(2026, 12, 11), TODAY)
    with pytest.raises(ValueError):
        plan_window(None, TODAY, backfill_days=-1)
