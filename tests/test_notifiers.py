from unittest.mock import MagicMock

import pytest
import requests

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


LEAKY_URL = "https://hooks.test/api/webhooks/123/SECRET-TOKEN"


def test_http_errors_do_not_leak_the_webhook_url():
    error = requests.HTTPError(
        f"403 Client Error: Forbidden for url: {LEAKY_URL}", response=MagicMock(status_code=403)
    )
    session = MagicMock()
    session.post.return_value.raise_for_status.side_effect = error
    with pytest.raises(RuntimeError) as info:
        WebhookNotifier(LEAKY_URL, session=session).send_text("hi")
    assert "SECRET-TOKEN" not in str(info.value) and "403" in str(info.value)


def test_network_errors_do_not_leak_the_webhook_url():
    session = MagicMock()
    session.post.side_effect = requests.ConnectionError(
        "Max retries: /api/webhooks/123/SECRET-TOKEN"
    )
    with pytest.raises(RuntimeError) as info:
        WebhookNotifier(LEAKY_URL, session=session).send_text("hi")
    assert "SECRET-TOKEN" not in str(info.value)
    assert info.value.__cause__ is None and info.value.__suppress_context__
