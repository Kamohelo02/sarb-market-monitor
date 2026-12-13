"""Local observation store (SQLite). Writes are upserts, so re-running is always safe."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterable
from datetime import date, datetime, timezone
from pathlib import Path
from types import TracebackType

from sarb_market_monitor.monitor.models import Observation

_SCHEMA = """
CREATE TABLE IF NOT EXISTS observations (
    indicator   TEXT NOT NULL,
    obs_date    TEXT NOT NULL,
    value       REAL NOT NULL,
    ingested_at TEXT NOT NULL,
    PRIMARY KEY (indicator, obs_date)
)
"""

# Insert a new row, or update the existing one for the same (indicator, date).
_UPSERT = """
INSERT INTO observations (indicator, obs_date, value, ingested_at)
VALUES (?, ?, ?, ?)
ON CONFLICT (indicator, obs_date)
DO UPDATE SET value = excluded.value, ingested_at = excluded.ingested_at
"""


class SqliteObservationStore:
    def __init__(self, path: Path | str) -> None:
        if str(path) != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(path)
        self._conn.execute(_SCHEMA)
        self._conn.commit()

    def upsert(
        self, observations: Iterable[Observation], ingested_at: datetime | None = None
    ) -> int:
        """Write observations; returns how many rows were written (inserted or updated)."""
        stamp = (ingested_at or datetime.now(timezone.utc)).isoformat()
        rows = [(o.indicator, o.obs_date.isoformat(), o.value, stamp) for o in observations]
        with self._conn:  # one transaction: all rows are saved, or none are
            self._conn.executemany(_UPSERT, rows)
        return len(rows)

    def latest_date(self, indicator: str) -> date | None:
        """The watermark: newest date stored for this indicator, or None if nothing yet."""
        row = self._conn.execute(
            "SELECT MAX(obs_date) FROM observations WHERE indicator = ?", (indicator,)
        ).fetchone()
        return date.fromisoformat(row[0]) if row and row[0] else None

    def load(self, indicator: str) -> list[Observation]:
        """All stored observations for one indicator, oldest first."""
        cursor = self._conn.execute(
            "SELECT obs_date, value FROM observations WHERE indicator = ? ORDER BY obs_date",
            (indicator,),
        )
        return [Observation(indicator, date.fromisoformat(d), v) for d, v in cursor]

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> SqliteObservationStore:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()
