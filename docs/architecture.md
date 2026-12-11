# Architecture

```
SARB web API ─> Bronze (raw JSON) ─> Silver (market_observations) ─> Monitor (rules) ─> Alerts
                                                │                                        │
                                                └──────────── Gold (facts/dims) ─> Power BI
     Fabric Data Factory pipeline orchestrates notebooks that call src/sarb_market_monitor
```

## Grain decisions
- Currency rates: daily. Commodity indices: daily or monthly depending on the SARB series.
- Silver stores everything in long format: one row per (indicator, date, value).

## Incremental loading
SARB loads use a watermark (latest date already stored) and request only newer observations.
Writes are idempotent: re-running a day must not create duplicates (merge on natural key).

## Data quality
Rules in `quality/checks.py` run between layers and fail the pipeline on violation.
