# Alert threshold tuning

## Method
Each rule was replayed over stored SARB history with `python -m sarb_market_monitor backtest`.
The aim was an alert rate of roughly 2 to 8 percent of observations: rare enough to stay
meaningful, frequent enough to be useful. Data: 82 to 84 daily observations per indicator,
17 Aug to 11 Dec 2026.

## Results

| Indicator and rule | Before | After | Alerts before | Alerts after |
|---|---|---|---|---|
| EUR/ZAR pct_change | 1.5% | 1.0% | 0 (0.0%) | 6 (7.2%) |
| GBP/ZAR pct_change | 1.5% | 1.0% | 0 (0.0%) | 4 (4.8%) |
| Gold (USD) pct_change | 2.0% | 3.0% | 14 (16.7%) | 6 (7.1%) |

Unchanged and already in band: USD/ZAR pct_change 1.5% (1.2%), Rand effective rate
pct_change 1.0% (4.8%), Gold (ZAR) pct_change 2.5% (7.3%), and all zscore rules.

## range_break finding
A 60-observation window was tried in place of 30. The raw alert rate fell, but only because
the rule cannot fire during its warm-up. Measured over the days it could fire on, the longer
window was slightly worse (USD/ZAR: 28% with 30, 35% with 60; Gold USD: 30% and 33%).
The window was reverted to 30. In a trending market a new-high rule fires often by design,
so range_break is treated as an info-level signal and not delivered as a notification.

## Limitations
- About four months of history is a single market regime. These thresholds are a calibrated
  starting point, not final values.
- The backtest rate divides by evaluable observations, meaning those after a rule's
  warm-up (31 for zscore, 30 for range_break). Early versions divided by all
  observations, which understated those rules. The tables above were produced before
  this fix; the pct_change figures change by less than 0.2 percentage points.
- Results are not trading advice.
