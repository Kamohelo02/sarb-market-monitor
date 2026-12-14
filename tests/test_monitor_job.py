import json
from datetime import date, timedelta
from unittest.mock import MagicMock

import pytest

from sarb_market_monitor.monitor.alerting import FileAlertStore, WebhookNotifier, format_alert
from sarb_market_monitor.monitor.job import run_monitor
from sarb_market_monitor.monitor.models import Observation
from sarb_market_monitor.monitor.rules import PctChangeRule, RangeBreakRule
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


def _series(values, name="Gold (USD)"):
    start = date(2026, 1, 1)
    return [Observation(name, start + timedelta(days=i), v) for i, v in enumerate(values)]


def _range_item():
    return WatchItem("Gold (USD)", "mineral", "X", (RangeBreakRule(window=3, group="mineral"),))


def test_info_alerts_are_not_delivered_by_default(tmp_path):
    series = {"Gold (USD)": _series([100, 100, 100, 100, 101])}
    notifier = Recorder()
    store = FileAlertStore(tmp_path / "alerts.jsonl")
    assert run_monitor([_range_item()], series, store, notifier) == []
    assert notifier.sent == []


def test_min_severity_info_delivers_everything(tmp_path):
    series = {"Gold (USD)": _series([100, 100, 100, 100, 101])}
    store = FileAlertStore(tmp_path / "alerts.jsonl")
    delivered = run_monitor([_range_item()], series, store, Recorder(), min_severity="info")
    assert len(delivered) == 1 and delivered[0].severity == "info"


def test_since_ignores_older_alerts(tmp_path):
    item = WatchItem("Gold (USD)", "mineral", "X", (PctChangeRule(2.0, "mineral"),))
    series = {"Gold (USD)": _series([100, 110, 110, 121])}
    store = FileAlertStore(tmp_path / "alerts.jsonl")
    delivered = run_monitor([item], series, store, Recorder(), since=date(2026, 1, 3))
    assert [a.obs_date for a in delivered] == [date(2026, 1, 4)]


def test_unknown_severity_is_rejected(tmp_path):
    items, series = _data()
    store = FileAlertStore(tmp_path / "alerts.jsonl")
    with pytest.raises(ValueError):
        run_monitor(items, series, store, Recorder(), min_severity="loud")


class TextRecorder:
    def __init__(self, fail=False):
        self.texts, self.fail = [], fail

    def send_text(self, text):
        if self.fail:
            raise RuntimeError("down")
        self.texts.append(text)


def _two_gold_items():
    items = [
        WatchItem(name, "mineral", "X", (PctChangeRule(2.0, "mineral"),))
        for name in ("Gold (USD)", "Gold (ZAR)")
    ]
    series = {item.name: _series([100, 110], item.name) for item in items}
    return items, series


def test_digest_sends_one_message_and_records_every_alert(tmp_path):
    items, series = _two_gold_items()
    store, notifier = FileAlertStore(tmp_path / "alerts.jsonl"), TextRecorder()
    delivered = run_monitor(items, series, store, notifier, digest=True)
    assert len(delivered) == 2 and len(notifier.texts) == 1
    assert "Gold (USD)" in notifier.texts[0] and "Gold (ZAR)" in notifier.texts[0]
    assert run_monitor(items, series, store, notifier, digest=True) == []
    assert len(notifier.texts) == 1


def test_failed_digest_records_nothing_so_the_next_run_retries(tmp_path):
    items, series = _two_gold_items()
    store = FileAlertStore(tmp_path / "alerts.jsonl")
    assert run_monitor(items, series, store, TextRecorder(fail=True), digest=True) == []
    assert store.seen_keys() == set()
    assert len(run_monitor(items, series, store, TextRecorder(), digest=True)) == 2
