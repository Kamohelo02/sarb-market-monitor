import pytest

from sarb_market_monitor.quality.checks import (
    DataQualityError,
    check_no_nulls,
    check_not_empty,
    check_unique,
)


def test_not_empty():
    check_not_empty([{"a": 1}])
    with pytest.raises(DataQualityError):
        check_not_empty([])


def test_no_nulls():
    check_no_nulls([{"a": 1}], ["a"])
    with pytest.raises(DataQualityError):
        check_no_nulls([{"a": None}], ["a"])


def test_unique():
    check_unique([{"d": 1}, {"d": 2}], ["d"])
    with pytest.raises(DataQualityError):
        check_unique([{"d": 1}, {"d": 1}], ["d"])
