import json
from datetime import date, timedelta
from unittest.mock import MagicMock

from sarb_market_monitor.monitor.alerting import FileAlertStore, WebhookNotifier, format_alert
from sarb_market_monitor.monitor.job import run_monitor
from sarb_market_monitor.monitor.models import Observation
from sarb_market_monitor.monitor.rules import PctChangeRule
from sarb_market_monitor.monitor.watchlist import WatchItem, load_watchlist


class Recorder:
    def __init__(self, fail=False):
        self.sent, self.fail = [], fail

    def send(self, alert):
        if self.fail:
            raise RuntimeError("down")
        self.sent.append(alert)


def _data():
    start = date(2026, 1, 1)
    obs = [
        Observation("Gold (USD)", start + timedelta(days=i), v) for i, v in enumerate([100, 110])
    ]
    item = WatchItem("Gold (USD)", "mineral", "X", (PctChangeRule(2.0, "mineral"),))
    return [item], {"Gold (USD)": obs}


def test_second_run_sends_nothing_new(tmp_path):
    items, series = _data()
    store, notifier = FileAlertStore(tmp_path / "alerts.jsonl"), Recorder()
    assert len(run_monitor(items, series, store, notifier)) == 1
    assert run_monitor(items, series, store, notifier) == []
    assert len(notifier.sent) == 1


def test_failed_delivery_is_retried_next_run(tmp_path):
    items, series = _data()
    store = FileAlertStore(tmp_path / "alerts.jsonl")
    assert run_monitor(items, series, store, Recorder(fail=True)) == []
    assert len(run_monitor(items, series, store, Recorder())) == 1


def test_missing_series_is_skipped(tmp_path):
    items, _ = _data()
    assert run_monitor(items, {}, FileAlertStore(tmp_path / "a.jsonl"), Recorder()) == []


def test_webhook_posts_message_without_exposing_url():
    items, series = _data()
    session = MagicMock()
    notifier = WebhookNotifier("https://hooks.test/secret", session=session)
    alert = run_monitor(items, series, MagicMock(seen_keys=lambda: set()), notifier)[0]
    args, kwargs = session.post.call_args
    assert args[0] == "https://hooks.test/secret"
    assert kwargs["json"] == {"text": format_alert(alert)}


def test_load_watchlist(tmp_path):
    path = tmp_path / "w.json"
    path.write_text(
        json.dumps(
            {
                "indicators": [
                    {
                        "name": "A",
                        "group": "currency",
                        "timeseries_code": None,
                        "rules": {
                            "pct_change": 1.0,
                            "zscore": {"z": 3},
                            "range_break": {"window": 10},
                        },
                    }
                ]
            }
        )
    )
    items = load_watchlist(path)
    assert items[0].group == "currency" and len(items[0].rules) == 3
