"""Backtest alert rules against stored history to see how often each would have fired."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from sarb_market_monitor.monitor.models import Observation
from sarb_market_monitor.monitor.rules import Rule, evaluate


@dataclass(frozen=True)
class BacktestRow:
    indicator: str
    rule: str
    observations: int
    evaluable: int  # observations the rule could actually judge (after its warm-up)
    alerts: int

    @property
    def alert_rate_pct(self) -> float:
        """Share of evaluable observations on which the rule raised an alert."""
        return self.alerts / self.evaluable * 100 if self.evaluable else 0.0


def backtest(
    indicator: str, series: Sequence[Observation], rules: Sequence[Rule]
) -> list[BacktestRow]:
    """Run each rule on its own over the whole history and count its alerts."""
    return [
        BacktestRow(
            indicator,
            rule.name,
            len(series),
            max(len(series) - rule.min_history, 0),
            len(evaluate(series, [rule])),
        )
        for rule in rules
    ]


def format_backtest(rows: Sequence[BacktestRow]) -> str:
    header = f"{'indicator':<22}{'rule':<14}{'obs':>5}{'eval':>6}{'alerts':>8}{'rate %':>9}"
    lines = [header, "-" * len(header)]
    for r in rows:
        lines.append(
            f"{r.indicator:<22}{r.rule:<14}{r.observations:>5}{r.evaluable:>6}"
            f"{r.alerts:>8}{r.alert_rate_pct:>9.1f}"
        )
    return "\n".join(lines)
