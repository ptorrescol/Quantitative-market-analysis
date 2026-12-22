# The testing engine

`edgetest` turns daily prices and quarterly accounts into a monthly table that holds only
what was known at the time, builds portfolios from it, and runs the full protocol on a signal.

## Commands

```
pip install -e ".[dev]"
export EDGETEST_DATA_ROOT=/path/to/wrds            # licensed data, not included
python -m edgetest calibrate --out results/raw     # compare our factors with the published ones
python -m edgetest batch --out results/raw         # the same check, then every registered edge
python -m edgetest holdout H010 --out results/raw  # final exam on 2017 onwards, once per edge
```

`configs/data.yaml` maps our names to the column names in the data. `configs/protocol.yaml`
holds every fixed number of the protocol.

## Modules

| Step | Module | Job |
|---|---|---|
| Read | `db.py`, `seal.py` | load the data and cut it at the end of 2016; open the rest once per registered edge |
| Prepare | `panel.py` | monthly returns, including companies that were delisted |
| | `fundamentals.py` | company accounts, dated by when they became public |
| | `industries.py`, `costs.py` | industries; trading costs by year and company size |
| Rank | `signals.py` | the 16 signals and the control variables |
| | `portfolios.py` | groups on NYSE breakpoints, returns, turnover and costs |
| Test | `stats.py`, `regressions.py` | t-statistics, bootstrap, corrections for many tests, Fama–MacBeth |
| | `battery.py` | every test and stress test, and the suggested verdict |
| | `registry.py` | count of every test ever run |
| Check | `factors.py`, `published.py`, `calibrate.py` | our factors against Kenneth French's |
| | `synthetic.py` | simulated markets with known answers and look-ahead traps |
| Run | `batch.py`, `cli.py`, `config.py`, `report.py` | one job for all edges, the commands, settings and tables |
