# Monitoring design

1. Ingest SARB payloads to bronze (raw JSON, ingest-date partitions).
2. Normalise to `Observation(indicator, obs_date, value)` rows in silver.
3. `run_monitor` evaluates rules per watchlist item, filters alerts already sent, notifies,
   and records delivered alerts.
4. Fabric: a scheduled Data Factory pipeline runs ingest, then the monitor notebook, daily.

Open item: SARB payload shapes and timeseries codes for gold/platinum are confirmed only after
running `scripts/explore_sarb.py`; the normaliser is written against that output.
