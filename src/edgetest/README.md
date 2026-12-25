# The testing engine

`edgetest` turns daily prices and quarterly accounts into a monthly table that holds only
what was known at the time, builds portfolios from it, and runs the full protocol on a signal.

## Commands

```
pip install -e ".[dev]"
export EDGETEST_DATA_ROOT=/path/to/wrds            # licensed data, not included
python -m edgetest calibrate --out results/raw     # compare our factors with the published ones
python -m edgetest batch H017 --out results/raw    # the same check, then these edges on 1990-2016
python -m edgetest full H017 --out results/raw     # the same, then the final exam on 2017 onwards
                                                   # for the edges that earned it, once per edge
```

Outside data (patents, or any ready-made signal) goes in the folder named by `EDGETEST_EXTRA_ROOT`. The format is
described at the top of [`extra.py`](extra.py).

`configs/data.yaml` maps our names to the column names in the data. `configs/protocol.yaml`
holds every fixed number of the protocol.

## Modules

| Step | Module | Job |
|---|---|---|
| Read | `db.py`, `seal.py` | load the data and cut it at the end of 2016; open the rest once per registered edge |
| Prepare | `panel.py` | monthly returns, including companies that were delisted |
| | `fundamentals.py` | company accounts, dated by when they became public |
| | `industries.py`, `costs.py` | industries; trading costs by year and company size |
| | `extra.py` | signals from outside data, dated by when they became public |
| | `inventions.py` | the invention map: companies linked by their patents |
| | `company_links.py` | which stock an SEC filer had on the day of a filing |
| | `report_changes.py` | what companies rewrite in their annual reports |
| | `factory_heat.py` | how hot the furnaces of a company are, seen from space, and whether its sales follow |
| | `company_values.py` | numbers known per company and day (new construction around factories, light at night), given to its stock |
| | `ratios.py` | 1,900 accounting ratios made by rule, and one score learned from their past |
| Rank | `signals.py` | the signals and the control variables |
| | `portfolios.py` | groups on NYSE breakpoints, returns, turnover and costs |
| Test | `stats.py`, `regressions.py` | t-statistics, bootstrap, corrections for many tests, Fama–MacBeth |
| | `battery.py` | every test and stress test, and the suggested verdict |
| | `timing.py` | index strategies: weekends, Mondays, nights, turn of the month |
| | `mix.py` | one edge made of many, with equal risk |
| | `final.py` | the final exam: who sits it, data checks, then the tests |
| | `registry.py` | count of every test ever run |
| Check | `factors.py`, `published.py`, `calibrate.py` | our factors against Kenneth French's |
| | `synthetic.py` | simulated markets with known answers and look-ahead traps |
| Run | `batch.py`, `cli.py`, `config.py`, `report.py` | one job for all edges, the commands, settings and tables |
