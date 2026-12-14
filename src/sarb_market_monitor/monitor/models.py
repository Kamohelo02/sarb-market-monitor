"""Plain data types shared by the monitoring modules."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import date

# Higher number = more serious. Used to decide which alerts are worth delivering.
SEVERITY_RANK = {"info": 0, "warning": 1, "critical": 2}


@dataclass(frozen=True)
class Observation:
    indicator: str
    obs_date: date
    value: float


@dataclass(frozen=True)
class Alert:
    indicator: str
    group: str  # "currency" or "mineral"
    rule: str
    severity: str  # info | warning | critical
    obs_date: date
    value: float
    previous: float | None
    detail: str

    @property
    def dedupe_key(self) -> str:
        """Same indicator + rule + date is the same alert, however often the job runs."""
        return f"{self.indicator}|{self.rule}|{self.obs_date.isoformat()}"

    def to_dict(self) -> dict:
        data = asdict(self)
        data["obs_date"] = self.obs_date.isoformat()
        data["dedupe_key"] = self.dedupe_key
        return data
