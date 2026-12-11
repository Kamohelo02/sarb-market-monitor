# SA Market Monitor (SARB-only)

A medallion-architecture data pipeline on **Microsoft Fabric** that ingests South African Reserve Bank (SARB) data and **monitors and alerts on movements in the rand and in South African mineral markets** (gold, platinum and other commodities the SARB publishes).

> Status: in development. See [docs/architecture.md](docs/architecture.md).

## Architecture

| Layer  | Contents | Where |
|--------|----------|-------|
| Bronze | Raw SARB JSON responses, untouched, partitioned by ingest date | Lakehouse `Files/bronze` |
| Silver | Typed, deduplicated Delta tables, e.g. long-format `market_observations` (indicator, date, value) | Lakehouse tables |
| Gold   | `dim_indicator`, `dim_date`, `fact_observation`, `fact_alert` | Lakehouse tables |

Orchestration: Fabric Data Factory pipeline calling thin notebooks. All logic lives in the
tested Python package under `src/`; notebooks only import and call it.

## Monitoring and alerting

`sarb_market_monitor.monitor` evaluates each watchlist indicator (`config/watchlist.json`) with:

- **pct_change**: large move versus the previous observation
- **zscore**: return unusual versus the last N observations
- **range_break**: new N-observation high or low

Alerts are de-duplicated by `indicator|rule|date`, delivered through a webhook notifier
(`ALERT_WEBHOOK_URL`, a secret), and recorded only after successful delivery, so failed
deliveries are retried on the next run. SARB publishes daily and monthly data, so this is
daily monitoring, not tick-level trading.

## Repository layout

```
.github/workflows/   CI: lint, format check, tests, wheel build, secret scan
docs/                architecture notes and decision records (adr/)
fabric/              Fabric items synced by workspace Git integration (notebooks, pipelines)
notebooks/           local/exploratory notebooks (not production)
scripts/             one-off helper scripts
sql/                 gold-layer SQL / views
src/sarb_market_monitor/ reusable package (config, secrets, clients, ingestion, quality)
tests/               pytest unit tests
data/                local data (gitignored)
```

## Local setup

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
cp .env.example .env                                  # then edit; .env is gitignored
make install                                          # installs package + dev tools + git hooks
make check                                            # lint + tests
python -m sarb_market_monitor.ingestion.sarb_job          # land SARB data in data/bronze
```

## Run with Docker

```bash
docker compose build
docker compose run --rm monitor     # lands SARB data in ./data/bronze
```

Secrets come from your local `.env` at runtime; `.dockerignore` keeps `.env` out of the image.

## Secrets and configuration

- Non-secret settings: environment variables / `.env` via `sarb_market_monitor.config`.
- Secrets: `sarb_market_monitor.secrets.get_secret()` reads an environment variable first, then
  Azure Key Vault (inside Fabric via `notebookutils`). Nothing is hardcoded, defaulted or logged.
- `.env` is gitignored; `.env.example` documents every variable with no real values.
- Guardrails: pre-commit runs gitleaks and private-key detection; CI repeats the secret scan.

## Git workflow

- `main` is protected: changes land through pull requests with passing CI.
- Branches: `feature/<topic>`, `fix/<topic>`, `docs/<topic>`.
- Commits follow [Conventional Commits](https://www.conventionalcommits.org/):
  `feat: add SARB incremental watermark`, `fix: handle empty FX response`.

## Using the package in Fabric

Build a wheel (`make build`), upload it to a Fabric **Environment** as a custom library,
attach the Environment to your notebooks, then `from sarb_market_monitor.ingestion import sarb_job`.
