"""Write raw payloads to the bronze layer, untouched, partitioned by ingestion date."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def write_raw_json(
    payload: Any,
    *,
    source: str,
    dataset: str,
    base_path: Path,
    now: datetime | None = None,
) -> Path:
    """Save `payload` as base_path/source/dataset/ingest_date=YYYY-MM-DD/dataset_<ts>.json."""
    now = now or datetime.now(timezone.utc)
    target_dir = Path(base_path) / source / dataset / f"ingest_date={now:%Y-%m-%d}"
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{dataset}_{now:%Y%m%dT%H%M%SZ}.json"
    target.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return target
