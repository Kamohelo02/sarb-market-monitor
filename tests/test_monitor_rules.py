from datetime import date, timedelta

from sarb_market_monitor.monitor.models import Observation
from sarb_market_monitor.monitor.rules import PctChangeRule, RangeBreakRule, ZScoreRule, evaluate


def series(values, name="USD/ZAR", start=date(2026, 1, 1)):
    return [Observation(name, start + timedelta(days=i), v) for i, v in enumerate(values)]


def test_pct_change_fires_and_scales_severity():
    rule = PctChangeRule(2.0, "currency")
    alerts = evaluate(series([100, 103]), [rule])
    assert len(alerts) == 1 and alerts[0].severity == "warning"
    critical = evaluate(series([100, 105]), [rule])
    assert critical[0].severity == "critical"


def test_pct_change_quiet_for_small_moves():
    assert evaluate(series([100, 100.5]), [PctChangeRule(2.0)]) == []


def test_zscore_needs_history_then_flags_outlier():
    calm = [100 + (i % 2) * 0.1 for i in range(31)]
    assert evaluate(series(calm), [ZScoreRule(window=30, z_threshold=3)]) == []
    spike = series(calm + [110])
    alerts = evaluate(spike, [ZScoreRule(window=30, z_threshold=3)])
    assert len(alerts) == 1 and alerts[0].obs_date == spike[-1].obs_date


def test_range_break_new_high_and_low():
    base = [100.0] * 5
    assert evaluate(series(base + [101]), [RangeBreakRule(window=5)])[0].detail.endswith("high")
    assert evaluate(series(base + [99]), [RangeBreakRule(window=5)])[0].detail.endswith("low")


def test_since_skips_old_points_and_rerun_is_deterministic():
    data = series([100, 103, 100, 104])
    rule = PctChangeRule(2.0)
    all_alerts = evaluate(data, [rule])
    recent = evaluate(data, [rule], since=date(2026, 1, 3))
    assert len(all_alerts) == 3 and len(recent) == 1
    assert evaluate(data, [rule]) == all_alerts
