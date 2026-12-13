from datetime import date
from unittest.mock import MagicMock

from sarb_market_monitor.ingestion.sync import sync_all
from sarb_market_monitor.monitor.watchlist import WatchItem
from sarb_market_monitor.storage.observation_store import SqliteObservationStore

TODAY = date(2026, 12, 13)
USD = WatchItem("USD/ZAR", "currency", "EXCX135D", ())
GOLD = WatchItem("Gold (USD)", "mineral", "GDPL201D", ())

ROWS = [
    {"Period": "2026-12-11T00:00:00", "Value": 17.5534},
    {"Period": "2026-12-10T00:00:00", "Value": 17.4609},
]


def make_client(rows=ROWS):
    client = MagicMock()
    client.timeseries.return_value = rows
    return client


def test_first_run_backfills_and_stores(tmp_path):
    client = make_client()
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        report = sync_all([USD], client, store, TODAY)
        assert report.ok and report.written == {"USD/ZAR": 2}
        assert store.latest_date("USD/ZAR") == date(2026, 12, 11)
    client.timeseries.assert_called_once_with("EXCX135D", date(2026, 8, 15), TODAY)


def test_second_run_only_asks_for_recent_days(tmp_path):
    client = make_client()
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        sync_all([USD], client, store, TODAY)
        client.timeseries.reset_mock()
        sync_all([USD], client, store, TODAY)
    client.timeseries.assert_called_once_with("EXCX135D", date(2026, 12, 8), TODAY)


def test_rerunning_never_creates_duplicates(tmp_path):
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        for _ in range(3):
            sync_all([USD], make_client(), store, TODAY)
        assert len(store.load("USD/ZAR")) == 2


def test_item_without_a_code_is_skipped(tmp_path):
    client = make_client()
    nameless = WatchItem("Mystery", "mineral", None, ())
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        report = sync_all([nameless], client, store, TODAY)
    assert report.written == {"Mystery": 0}
    client.timeseries.assert_not_called()


def test_one_failure_does_not_stop_the_others(tmp_path):
    client = MagicMock()
    client.timeseries.side_effect = [RuntimeError("SARB down"), ROWS]
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        report = sync_all([USD, GOLD], client, store, TODAY)
        assert store.load("Gold (USD)") != []
    assert not report.ok
    assert report.failed == {"USD/ZAR": "SARB down"}
    assert report.written == {"Gold (USD)": 2}


def test_raw_response_is_kept_in_bronze(tmp_path):
    bronze = tmp_path / "bronze"
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        sync_all([USD], make_client(), store, TODAY, bronze_path=bronze)
    files = list((bronze / "sarb" / "timeseries_EXCX135D").rglob("*.json"))
    assert len(files) == 1
