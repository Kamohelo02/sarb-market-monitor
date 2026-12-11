from datetime import date
from unittest.mock import MagicMock

from sarb_market_monitor.clients.sarb import SarbClient


def _client_with(payload):
    response = MagicMock()
    response.json.return_value = payload
    session = MagicMock()
    session.get.return_value = response
    return SarbClient("https://example.test/api/", timeout=7, session=session), session


def test_timeseries_builds_expected_url():
    client, session = _client_with([{"x": 1}])
    result = client.timeseries("ABC123", date(2026, 1, 1), date(2026, 1, 31))
    assert result == [{"x": 1}]
    session.get.assert_called_once_with(
        "https://example.test/api/WebIndicators/Shared/GetTimeseriesObservations/"
        "ABC123/2026-01-01/2026-01-31",
        timeout=7,
    )


def test_http_errors_propagate():
    client, session = _client_with({})
    session.get.return_value.raise_for_status.side_effect = RuntimeError("boom")
    try:
        client.home_page_rates()
    except RuntimeError as exc:
        assert str(exc) == "boom"
    else:
        raise AssertionError("expected error")
