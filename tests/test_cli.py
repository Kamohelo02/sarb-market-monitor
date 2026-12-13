import json
from datetime import date
from unittest.mock import MagicMock

import pytest

from sarb_market_monitor.cli import main, run_sync
from sarb_market_monitor.config import Settings
from sarb_market_monitor.storage.observation_store import SqliteObservationStore

ROWS = [
    {"Period": "2026-12-11T00:00:00", "Value": 17.5534},
    {"Period": "2026-12-10T00:00:00", "Value": 17.4609},
]


def make_settings(tmp_path):
    watchlist = tmp_path / "watchlist.json"
    watchlist.write_text(
        json.dumps(
            {
                "indicators": [
                    {
                        "name": "USD/ZAR",
                        "group": "currency",
                        "timeseries_code": "EXCX135D",
                        "rules": {"pct_change": 1.5},
                    }
                ]
            }
        )
    )
    return Settings(
        "local",
        "INFO",
        "https://x.test",
        5,
        tmp_path / "bronze",
        None,
        store_path=tmp_path / "obs.db",
        watchlist_path=watchlist,
    )


def test_run_sync_stores_observations_and_returns_zero(tmp_path):
    settings = make_settings(tmp_path)
    client = MagicMock()
    client.timeseries.return_value = ROWS
    assert run_sync(settings, client, today=date(2026, 12, 13)) == 0
    with SqliteObservationStore(settings.store_path) as store:
        assert store.latest_date("USD/ZAR") == date(2026, 12, 11)


def test_run_sync_returns_one_when_an_indicator_fails(tmp_path):
    client = MagicMock()
    client.timeseries.side_effect = RuntimeError("SARB down")
    assert run_sync(make_settings(tmp_path), client, today=date(2026, 12, 13)) == 1


def test_a_command_is_required():
    with pytest.raises(SystemExit):
        main([])
