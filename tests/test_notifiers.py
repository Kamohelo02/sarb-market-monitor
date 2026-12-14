from unittest.mock import MagicMock

import pytest

from sarb_market_monitor.monitor.alerting import ConsoleNotifier, WebhookNotifier


def test_console_notifier_prints_text(capsys):
    ConsoleNotifier().send_text("hello digest")
    assert capsys.readouterr().out == "hello digest\n"


def test_long_text_is_posted_as_several_short_messages():
    session = MagicMock()
    notifier = WebhookNotifier("https://hooks.test/secret", session=session)
    notifier.send_text("\n".join("x" * 100 for _ in range(50)))
    assert session.post.call_count >= 3
    for call in session.post.call_args_list:
        assert len(call.kwargs["json"]["text"]) <= 1900


def test_payload_key_is_configurable_for_discord():
    session = MagicMock()
    WebhookNotifier("https://hooks.test/secret", payload_key="content", session=session).send_text(
        "hi"
    )
    assert session.post.call_args.kwargs["json"] == {"content": "hi"}


def test_a_failed_post_raises_so_the_job_does_not_record_the_alert():
    session = MagicMock()
    session.post.return_value.raise_for_status.side_effect = RuntimeError("403")
    notifier = WebhookNotifier("https://hooks.test/secret", session=session)
    with pytest.raises(RuntimeError):
        notifier.send_text("hi")
