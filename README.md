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
Phases 3 and 4. The testing engine passes its tests on simulated markets, and the
first 16 edges are registered. No edge has been tested on real data yet. Sample window: January 1990 to latest, with 2017 onwards sealed.

## The engine
`src/edgetest/` turns daily prices and quarterly accounts into a point-in-time
monthly panel, builds portfolios, and runs the full protocol on one signal.

| Module | Job |
|---|---|
| `seal.py`, `db.py` | cut the data at the holdout; open it once per registered hypothesis |
| `panel.py`, `fundamentals.py` | returns with delistings, and accounts dated by when they were public |
| `portfolios.py`, `costs.py` | NYSE-breakpoint sorts, turnover, costs by year and company size |
| `stats.py`, `regressions.py` | Newey–West, bootstrap, multiple testing, Fama–MacBeth |
| `battery.py` | every test and stress test, with limits fixed beforehand |
| `signals.py` | the 16 registered signals and the controls |
| `batch.py` | one job: factor check, then every edge whose inputs passed |
| `factors.py`, `published.py`, `calibrate.py` | our factors against Kenneth French's |
| `synthetic.py` | simulated markets with known answers and look-ahead traps |

```
pip install -e ".[dev]"
pytest                                             # simulated data only
export EDGETEST_DATA_ROOT=/path/to/wrds            # licensed data, not included
python -m edgetest batch --out results/raw         # factor check, then every registered edge
python -m edgetest holdout H010 --out results/raw  # final exam, once per edge
```

## Data
The data (CRSP and Compustat via WRDS) are licensed and are **not** included in
this repository. Only code, methodology and aggregate results are published.
