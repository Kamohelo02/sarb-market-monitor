from datetime import date

from sarb_market_monitor.transform.observations import parse_period, to_observations

# Shaped like the real SARB GetTimeseriesObservations response (newest first).
SAMPLE = [
    {
        "Period": "2026-12-11T00:00:00",
        "Timeseries": "Rand per US Dollar",
        "Value": 17.5534,
        "FormatNumber": "0.0000",
        "FormatDate": "yyyy-MM-dd",
    },
    {"Period": "2026-12-10T00:00:00", "Timeseries": "Rand per US Dollar", "Value": 17.4609},
    # Real payloads sometimes omit the series name entirely.
    {"Period": "2026-11-02T00:00:00", "Value": 16.6795},
]


def test_parse_period_drops_the_time_part():
    assert parse_period("2026-12-11T00:00:00") == date(2026, 12, 11)


def test_rows_become_observations_sorted_oldest_first():
    result = to_observations("USD/ZAR", SAMPLE)
    assert [o.obs_date for o in result] == [
        date(2026, 11, 2),
        date(2026, 12, 10),
        date(2026, 12, 11),
    ]
    assert result[-1].value == 17.5534
    assert {o.indicator for o in result} == {"USD/ZAR"}


def test_unusable_rows_are_skipped():
    rows = [
        {"Period": "2026-12-11T00:00:00", "Value": None},
        {"Period": "not-a-date", "Value": 1.0},
        {"Value": 2.0},
        {"Period": "2026-12-10T00:00:00", "Value": 3.0},
    ]
    result = to_observations("X", rows)
    assert len(result) == 1 and result[0].value == 3.0


def test_duplicate_dates_keep_the_last_row():
    rows = [
        {"Period": "2026-12-10T00:00:00", "Value": 1.0},
        {"Period": "2026-12-10T00:00:00", "Value": 2.0},
    ]
    assert to_observations("X", rows)[0].value == 2.0
