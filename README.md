# Quant-analysis

Testing whether stock-market edges (anomalies) are real, using a pre-committed,
falsification-first protocol on US equity data (CRSP and Compustat).

Most backtests that look good are wrong because of look-ahead bias,
survivorship bias, microcaps, transaction costs, or simply testing many ideas
and keeping the best. This project fixes the rules before looking at the data
and reports every result, including the failures.

## Documents
- [Research plan](docs/RESEARCH_PLAN.md): the question, phases and the list of edges to test.
- [Testing protocol](docs/TESTING_PROTOCOL.md): the rules every edge must pass.
- [Hypotheses](hypotheses/): pre-registrations, the registry of every test, and the holdout log.

## Status
Phase 0: planning and setup. Sample window: January 1990 to latest.

## Data
The data (CRSP and Compustat via WRDS) are licensed and are **not** included in
this repository. Only code, methodology and aggregate results are published.
