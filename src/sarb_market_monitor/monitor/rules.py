"""Detection rules. Pure functions over ordered observations, so they are easy to test."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date
from statistics import mean, pstdev
from typing import Protocol

from sarb_market_monitor.monitor.models import Alert, Observation


class Rule(Protocol):
    name: str

    @property
    def min_history(self) -> int:
        """How many earlier observations the rule needs before it can fire."""
        ...

    def check(self, history: Sequence[Observation], current: Observation) -> Alert | None: ...


def _alert(
    current: Observation,
    group: str,
    rule: str,
    severity: str,
    previous: float | None,
    detail: str,
) -> Alert:
    return Alert(
        current.indicator, group, rule, severity, current.obs_date, current.value, previous, detail
    )


@dataclass(frozen=True)
class PctChangeRule:
    """Alert when the move versus the previous observation is large."""

    threshold_pct: float
    group: str = "market"
    name: str = "pct_change"

    @property
    def min_history(self) -> int:
        return 1

    def check(self, history: Sequence[Observation], current: Observation) -> Alert | None:
        if not history or history[-1].value == 0:
            return None
        prev = history[-1].value
        change = (current.value - prev) / abs(prev) * 100
        if abs(change) < self.threshold_pct:
            return None
        severity = "critical" if abs(change) >= 2 * self.threshold_pct else "warning"
        return _alert(
            current,
            self.group,
            self.name,
            severity,
            prev,
            f"{change:+.2f}% vs previous observation (threshold {self.threshold_pct}%)",
        )


@dataclass(frozen=True)
class ZScoreRule:
    """Alert when the latest return is unusual compared with recent returns."""

    window: int = 30
    z_threshold: float = 3.0
    group: str = "market"
    name: str = "zscore"

    @property
    def min_history(self) -> int:
        return self.window + 1

    def check(self, history: Sequence[Observation], current: Observation) -> Alert | None:
        recent = list(history[-(self.window + 1) :])
        if len(recent) < self.window + 1:
            return None  # not enough history to judge
        returns = [
            (b.value - a.value) / a.value
            for a, b in zip(recent, recent[1:], strict=False)
            if a.value
        ]
        sd = pstdev(returns)
        if sd == 0 or recent[-1].value == 0:
            return None
        latest = (current.value - recent[-1].value) / recent[-1].value
        z = (latest - mean(returns)) / sd
        if abs(z) < self.z_threshold:
            return None
        severity = "critical" if abs(z) >= 1.5 * self.z_threshold else "warning"
        return _alert(
            current,
            self.group,
            self.name,
            severity,
            recent[-1].value,
            f"return is {z:+.1f} standard deviations from the last {self.window} observations",
        )


@dataclass(frozen=True)
class RangeBreakRule:
    """Alert on a new N-observation high or low."""

    window: int = 30
    group: str = "market"
    name: str = "range_break"

    @property
    def min_history(self) -> int:
        return self.window

    def check(self, history: Sequence[Observation], current: Observation) -> Alert | None:
        prior = [o.value for o in history[-self.window :]]
        if len(prior) < self.window:
            return None
        if current.value > max(prior):
            kind = f"new {self.window}-observation high"
        elif current.value < min(prior):
            kind = f"new {self.window}-observation low"
        else:
            return None
        return _alert(current, self.group, self.name, "info", prior[-1], kind)


def evaluate(
    series: Sequence[Observation],
    rules: Sequence[Rule],
    since: date | None = None,
) -> list[Alert]:
    """Run every rule on each point after `since` (or every point if None).

    Re-running over the same data yields the same alerts, so downstream de-duplication
    by Alert.dedupe_key makes the whole job idempotent.
    """
    ordered = sorted(series, key=lambda o: o.obs_date)
    alerts: list[Alert] = []
    for i, current in enumerate(ordered):
        if since is not None and current.obs_date <= since:
            continue
        history = ordered[:i]
        for rule in rules:
            alert = rule.check(history, current)
            if alert:
                alerts.append(alert)
    return alerts
