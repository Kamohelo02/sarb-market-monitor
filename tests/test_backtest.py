from datetime import date, timedelta

from sarb_market_monitor.monitor.backtest import backtest, format_backtest
from sarb_market_monitor.monitor.models import Observation
from sarb_market_monitor.monitor.rules import PctChangeRule, RangeBreakRule, ZScoreRule


def series(values, name="USD/ZAR"):
    start = date(2026, 1, 1)
    return [Observation(name, start + timedelta(days=i), v) for i, v in enumerate(values)]


def test_rules_report_how_much_history_they_need():
    assert PctChangeRule(2.0).min_history == 1
    assert ZScoreRule(window=30).min_history == 31
    assert RangeBreakRule(window=30).min_history == 30


def test_flat_history_raises_no_alerts():
    rows = backtest("USD/ZAR", series([100.0] * 20), [PctChangeRule(2.0)])
    assert rows[0].alerts == 0 and rows[0].alert_rate_pct == 0.0


def test_a_single_jump_is_counted_once_over_evaluable_days():
    data = series([100.0] * 19 + [105.0])
    row = backtest("USD/ZAR", data, [PctChangeRule(2.0)])[0]
    assert (row.rule, row.observations, row.evaluable, row.alerts) == ("pct_change", 20, 19, 1)
    assert round(row.alert_rate_pct, 1) == 5.3


def test_warm_up_days_are_excluded_from_the_rate():
    data = series([100.0] * 10 + [101.0])
    row = backtest("USD/ZAR", data, [RangeBreakRule(window=5)])[0]
    assert (row.observations, row.evaluable, row.alerts) == (11, 6, 1)
    assert round(row.alert_rate_pct, 1) == 16.7


def test_each_rule_gets_its_own_row():
    data = series([100.0] * 10 + [101.0])
    rows = backtest("USD/ZAR", data, [PctChangeRule(5.0), RangeBreakRule(window=5)])
    assert [r.rule for r in rows] == ["pct_change", "range_break"]
    assert [r.alerts for r in rows] == [0, 1]


def test_history_shorter_than_the_warm_up_does_not_divide_by_zero():
    row = backtest("X", series([100.0] * 3), [ZScoreRule(window=30)])[0]
    assert row.evaluable == 0 and row.alert_rate_pct == 0.0


def test_empty_history_does_not_divide_by_zero():
    assert backtest("X", [], [PctChangeRule(2.0)])[0].alert_rate_pct == 0.0


def test_table_has_a_header_and_one_line_per_row():
    rows = backtest("USD/ZAR", series([100.0] * 19 + [105.0]), [PctChangeRule(2.0)])
    lines = format_backtest(rows).splitlines()
    assert lines[0].startswith("indicator") and "eval" in lines[0] and len(lines) == 3
    assert "USD/ZAR" in lines[2] and "pct_change" in lines[2]
