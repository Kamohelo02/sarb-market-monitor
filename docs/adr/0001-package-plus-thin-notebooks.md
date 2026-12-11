# ADR 0001: Keep logic in a tested package, notebooks stay thin

## Status
Accepted

## Context
Logic written directly in notebooks is hard to unit test, review and reuse.

## Decision
Business logic lives in `src/sarb_market_monitor` with unit tests and CI. Fabric notebooks import
the package (installed as a wheel in a Fabric Environment) and only wire inputs to outputs.

## Consequences
Better testability and reuse; requires a build-and-upload step when the package changes.
