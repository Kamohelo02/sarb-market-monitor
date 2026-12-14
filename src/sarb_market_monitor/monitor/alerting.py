"""Delivering alerts and remembering which ones were already sent."""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from pathlib import Path
from typing import Protocol

import requests

from sarb_market_monitor.monitor.digest import split_message
from sarb_market_monitor.monitor.models import Alert

logger = logging.getLogger(__name__)

_ICON = {"info": "i", "warning": "!", "critical": "!!"}


def format_alert(alert: Alert) -> str:
    prev = f" (prev {alert.previous:g})" if alert.previous is not None else ""
    return (
        f"[{_ICON.get(alert.severity, '?')} {alert.severity.upper()}] "
        f"{alert.group}: {alert.indicator} = {alert.value:g}{prev} on {alert.obs_date} - "
        f"{alert.detail}"
    )


class Notifier(Protocol):
    def send(self, alert: Alert) -> None: ...

    def send_text(self, text: str) -> None: ...


class ConsoleNotifier:
    def send(self, alert: Alert) -> None:
        print(format_alert(alert))

    def send_text(self, text: str) -> None:
        print(text)


class WebhookNotifier:
    """POSTs a JSON message to a chat webhook (Slack uses 'text', Discord uses 'content')."""

    def __init__(
        self,
        url: str,
        payload_key: str = "text",
        session: requests.Session | None = None,
        timeout: int = 15,
    ) -> None:
        self._url = url  # never log this value: it is a secret
        self._key = payload_key
        self._session = session or requests.Session()
        self._timeout = timeout

    def send(self, alert: Alert) -> None:
        self.send_text(format_alert(alert))
        logger.info("Alert delivered: %s", alert.dedupe_key)

    def send_text(self, text: str) -> None:
        """Post text as one or more messages, each short enough for the chat service."""
        for chunk in split_message(text):
            try:
                response = self._session.post(
                    self._url, json={self._key: chunk}, timeout=self._timeout
                )
                response.raise_for_status()
            except requests.RequestException as exc:
                # The library's own message contains the full URL, which is a secret.
                status = getattr(exc.response, "status_code", None)
                reason = f"HTTP {status}" if status else "network error"
                raise RuntimeError(f"webhook delivery failed ({reason})") from None


class AlertStore(Protocol):
    def seen_keys(self) -> set[str]: ...

    def add(self, alerts: Iterable[Alert]) -> None: ...


class MemoryAlertStore:
    """Remembers alerts for the current run only. Used by --dry-run so nothing is recorded."""

    def __init__(self) -> None:
        self._keys: set[str] = set()

    def seen_keys(self) -> set[str]:
        return set(self._keys)

    def add(self, alerts: Iterable[Alert]) -> None:
        self._keys.update(alert.dedupe_key for alert in alerts)


class FileAlertStore:
    """Append-only JSONL log of alerts already sent. Swap for a Delta table in Fabric."""

    def __init__(self, path: Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def seen_keys(self) -> set[str]:
        if not self.path.exists():
            return set()
        with self.path.open(encoding="utf-8") as fh:
            return {json.loads(line)["dedupe_key"] for line in fh if line.strip()}

    def add(self, alerts: Iterable[Alert]) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            for alert in alerts:
                fh.write(json.dumps(alert.to_dict()) + "\n")
