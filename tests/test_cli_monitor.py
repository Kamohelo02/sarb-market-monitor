import json
from datetime import date
from unittest.mock import MagicMock

from sarb_market_monitor.cli import run_monitor, run_test_webhook
from sarb_market_monitor.config import Settings
from sarb_market_monitor.monitor.models import Observation
from sarb_market_monitor.storage.observation_store import SqliteObservationStore

TODAY = date(2026, 12, 13)


def make_settings(tmp_path):
    """Settings with a one-indicator watchlist and a store holding a +10% jump on 11 Dec."""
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
    settings = Settings(
        "local",
        "INFO",
        "https://x.test",
        5,
        tmp_path / "bronze",
        None,
        store_path=tmp_path / "obs.db",
        watchlist_path=watchlist,
    )
    with SqliteObservationStore(settings.store_path) as store:
        store.upsert(
            [
                Observation("USD/ZAR", date(2026, 12, 10), 100.0),
                Observation("USD/ZAR", date(2026, 12, 11), 110.0),
            ]
        )
    return settings


def test_dry_run_prints_alerts_and_records_nothing(tmp_path, capsys):
    settings = make_settings(tmp_path)
    assert run_monitor(settings, today=TODAY, dry_run=True) == 0
    output = capsys.readouterr().out
    assert "USD/ZAR" in output and "CRITICAL" in output
    assert not (tmp_path / "alerts_sent.jsonl").exists()


def test_alerts_are_delivered_once_and_not_repeated(tmp_path):
    settings = make_settings(tmp_path)
    notifier = MagicMock()
    assert run_monitor(settings, notifier=notifier, today=TODAY) == 0
    assert run_monitor(settings, notifier=notifier, today=TODAY) == 0
    assert notifier.send.call_count == 1


def test_missing_webhook_secret_returns_two_and_sends_nothing(tmp_path, monkeypatch):
    monkeypatch.delenv("ALERT_WEBHOOK_URL", raising=False)
    assert run_monitor(make_settings(tmp_path), today=TODAY) == 2


def test_the_days_window_hides_older_alerts(tmp_path):
    settings = make_settings(tmp_path)
    notifier = MagicMock()
    run_monitor(settings, notifier=notifier, today=date(2026, 12, 20), days=3)
    notifier.send.assert_not_called()


def test_digest_mode_sends_a_single_grouped_message(tmp_path):
    notifier = MagicMock()
    settings = make_settings(tmp_path)
    assert run_monitor(settings, notifier=notifier, today=TODAY, digest=True) == 0
    notifier.send.assert_not_called()
    notifier.send_text.assert_called_once()
    assert "USD/ZAR" in notifier.send_text.call_args.args[0]


def test_dry_run_digest_prints_the_grouped_message(tmp_path, capsys):
    settings = make_settings(tmp_path)
    assert run_monitor(settings, today=TODAY, dry_run=True, digest=True) == 0
    assert "SARB market monitor:" in capsys.readouterr().out


def test_test_webhook_sends_one_message(tmp_path):
    notifier = MagicMock()
    assert run_test_webhook(make_settings(tmp_path), notifier) == 0
    notifier.send_text.assert_called_once()


def test_test_webhook_without_a_secret_returns_two(tmp_path, monkeypatch):
    monkeypatch.delenv("ALERT_WEBHOOK_URL", raising=False)
    assert run_test_webhook(make_settings(tmp_path)) == 2


def test_test_webhook_failure_returns_one(tmp_path):
    notifier = MagicMock()
    notifier.send_text.side_effect = RuntimeError("webhook delivery failed (HTTP 403)")
    assert run_test_webhook(make_settings(tmp_path), notifier) == 1
