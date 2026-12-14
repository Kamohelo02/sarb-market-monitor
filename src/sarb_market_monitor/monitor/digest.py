"""Turn a list of alerts into one readable message, and split it to fit chat limits."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from datetime import date

from sarb_market_monitor.monitor.models import SEVERITY_RANK, Alert

_LABEL = {"info": "INFO", "warning": "WARNING", "critical": "CRITICAL"}


def format_digest(alerts: Sequence[Alert]) -> str:
    """One message for many alerts: grouped by date (newest first), one entry per indicator.

    Several rules firing on the same indicator and day become a single entry that lists
    every reason, labelled with the most serious severity.
    """
    if not alerts:
        return ""

    days: dict[date, dict[str, list[Alert]]] = defaultdict(lambda: defaultdict(list))
    for alert in alerts:
        days[alert.obs_date][alert.indicator].append(alert)

    entries = sum(len(by_indicator) for by_indicator in days.values())
    lines = [f"SARB market monitor: {entries} indicator move(s), {len(alerts)} alert(s)"]
    for day in sorted(days, reverse=True):
        lines += ["", day.isoformat()]
        ranked = sorted(
            days[day].items(),
            key=lambda item: (-max(SEVERITY_RANK[a.severity] for a in item[1]), item[0]),
        )
        for indicator, group in ranked:
            worst = max(group, key=lambda a: SEVERITY_RANK[a.severity])
            prev = f" (prev {worst.previous:g})" if worst.previous is not None else ""
            lines.append(
                f"  [{_LABEL[worst.severity]}] {worst.group}: {indicator} = {worst.value:g}{prev}"
            )
            lines.extend(f"      - {alert.detail}" for alert in group)
    return "\n".join(lines)


def split_message(text: str, limit: int = 1900) -> list[str]:
    """Split text at line boundaries into chunks of at most `limit` characters.

    Chat services cap message length (Discord: 2000 characters). A single line longer than
    the limit is cut hard, which should never happen with our own digest lines.
    """
    chunks: list[str] = []
    current = ""
    for line in text.split("\n"):
        pieces = [line[i : i + limit] for i in range(0, len(line), limit)] or [""]
        for piece in pieces:
            candidate = f"{current}\n{piece}" if current else piece
            if len(candidate) <= limit:
                current = candidate
            else:
                chunks.append(current)
                current = piece
    if current:
        chunks.append(current)
    return chunks
