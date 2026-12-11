"""Loads the watchlist: which indicators to monitor and with which thresholds."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from sarb_market_monitor.monitor.rules import PctChangeRule, RangeBreakRule, Rule, ZScoreRule


@dataclass(frozen=True)
class WatchItem:
    name: str
    group: str  # currency | mineral
    timeseries_code: str | None
    rules: tuple[Rule, ...]


def load_watchlist(path: Path) -> list[WatchItem]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    items: list[WatchItem] = []
    for entry in raw["indicators"]:
        group = entry["group"]
        rules: list[Rule] = []
        cfg = entry.get("rules", {})
        if "pct_change" in cfg:
            rules.append(PctChangeRule(cfg["pct_change"], group))
        if "zscore" in cfg:
            rules.append(ZScoreRule(cfg["zscore"].get("window", 30), cfg["zscore"]["z"], group))
        if "range_break" in cfg:
            rules.append(RangeBreakRule(cfg["range_break"]["window"], group))
        items.append(WatchItem(entry["name"], group, entry.get("timeseries_code"), tuple(rules)))
    return items
