import json
from datetime import datetime, timezone

from sarb_market_monitor.ingestion.bronze import write_raw_json


def test_write_raw_json_partitions_by_ingest_date(tmp_path):
    now = datetime(2026, 12, 14, 8, 30, tzinfo=timezone.utc)
    path = write_raw_json({"a": 1}, source="sarb", dataset="fx", base_path=tmp_path, now=now)
    assert path == tmp_path / "sarb" / "fx" / "ingest_date=2026-12-14" / "fx_20261214T083000Z.json"
    assert json.loads(path.read_text()) == {"a": 1}
