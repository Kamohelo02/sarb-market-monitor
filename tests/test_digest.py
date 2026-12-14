from datetime import date

from sarb_market_monitor.monitor.digest import format_digest, split_message
from sarb_market_monitor.monitor.models import Alert


def alert(indicator, day, severity="warning", rule="pct_change", detail="moved", value=10.0):
    return Alert(indicator, "currency", rule, severity, date(2026, 11, day), value, 9.0, detail)


def test_no_alerts_gives_an_empty_message():
    assert format_digest([]) == ""


def test_rules_firing_on_the_same_indicator_and_day_become_one_entry():
    text = format_digest(
        [
            alert("USD/ZAR", 5, "warning", "pct_change", "-1.71% vs previous"),
            alert("USD/ZAR", 5, "critical", "zscore", "-4.0 standard deviations"),
        ]
    )
    assert text.splitlines()[0] == "SARB market monitor: 1 indicator move(s), 2 alert(s)"
    assert text.count("USD/ZAR =") == 1
    assert "[CRITICAL] currency: USD/ZAR" in text
    assert "-1.71% vs previous" in text and "-4.0 standard deviations" in text


def test_newest_day_first_and_most_serious_first_within_a_day():
    text = format_digest(
        [
            alert("EUR/ZAR", 5, "warning"),
            alert("GBP/ZAR", 5, "critical"),
            alert("USD/ZAR", 13, "warning"),
        ]
    )
    assert text.index("2026-11-13") < text.index("2026-11-05")
    assert text.index("GBP/ZAR") < text.index("EUR/ZAR")


def test_short_text_is_a_single_chunk():
    assert split_message("one\ntwo", limit=50) == ["one\ntwo"]


def test_long_text_splits_on_line_boundaries_and_respects_the_limit():
    text = "\n".join(f"line number {i:03d}" for i in range(40))
    chunks = split_message(text, limit=100)
    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)
    assert "\n".join(chunks) == text


def test_a_single_overlong_line_is_cut_hard():
    chunks = split_message("x" * 250, limit=100)
    assert [len(c) for c in chunks] == [100, 100, 50]
