from datetime import date

from sarb_market_monitor.monitor.models import Observation
from sarb_market_monitor.storage.observation_store import SqliteObservationStore


def obs(indicator, day, value):
    return Observation(indicator, date(2026, 12, day), value)


def test_empty_store_has_no_watermark_and_no_rows(tmp_path):
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        assert store.latest_date("USD/ZAR") is None
        assert store.load("USD/ZAR") == []


def test_upsert_then_load_returns_rows_oldest_first(tmp_path):
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        written = store.upsert([obs("USD/ZAR", 11, 17.55), obs("USD/ZAR", 9, 17.44)])
        assert written == 2
        assert [o.obs_date.day for o in store.load("USD/ZAR")] == [9, 11]
        assert store.latest_date("USD/ZAR") == date(2026, 12, 11)


def test_upsert_is_idempotent(tmp_path):
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        batch = [obs("USD/ZAR", 10, 17.46), obs("USD/ZAR", 11, 17.55)]
        store.upsert(batch)
        store.upsert(batch)
        assert len(store.load("USD/ZAR")) == 2


def test_upsert_updates_a_revised_value(tmp_path):
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        store.upsert([obs("USD/ZAR", 11, 17.55)])
        store.upsert([obs("USD/ZAR", 11, 17.60)])
        assert [o.value for o in store.load("USD/ZAR")] == [17.60]


def test_indicators_are_independent(tmp_path):
    with SqliteObservationStore(tmp_path / "obs.db") as store:
        store.upsert([obs("USD/ZAR", 11, 17.55), obs("Gold (USD)", 10, 3756.6)])
        assert store.latest_date("USD/ZAR") == date(2026, 12, 11)
        assert store.latest_date("Gold (USD)") == date(2026, 12, 10)
        assert len(store.load("Gold (USD)")) == 1


def test_data_survives_closing_and_reopening(tmp_path):
    path = tmp_path / "nested" / "obs.db"
    with SqliteObservationStore(path) as store:
        store.upsert([obs("USD/ZAR", 11, 17.55)])
    with SqliteObservationStore(path) as store:
        assert store.latest_date("USD/ZAR") == date(2026, 12, 11)
