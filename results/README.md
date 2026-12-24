# Results

36 ideas tested on US stocks, in two batches. **One passed every check:
[net operating assets](SECOND_BATCH.md#the-one-that-passed).**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/funnel-dark.svg">
  <img alt="Edges left after each step: 33 tested on 1990–2016, 5 strong enough, 2 still there in 2010–2016, 1 after costs and stress tests, and 1 on the locked years." src="figures/funnel-light.svg">
</picture>

The other three ideas came from our own earlier results, so only the years from 2017 can judge them. One did not
hold there, and two are waiting for their exam.

| Batch | What was tested | What came out |
|---|---|---|
| [First](FIRST_BATCH.md) | 16 famous edges, such as value, size and momentum | none passed |
| [Second](SECOND_BATCH.md) | 20 ideas: company accounts, prices, calendar rules and follow-ups | one passed |

## The numbers behind the pages

| File | What it holds |
|---|---|
| [`scorecard.csv`](scorecard.csv), [`scorecard_second_batch.csv`](scorecard_second_batch.csv) | returns, t-statistics and verdict of every edge |
| [`net_operating_assets.csv`](net_operating_assets.csv) | the edge that passed, period by period |
| [`factor_check.csv`](factor_check.csv), [`factor_check_2017_onwards.csv`](factor_check_2017_onwards.csv) | our factors against the published ones |

`python scripts/make_figures.py` redraws every chart and table from these files. Every test ever run, including
secondary versions, is in the [registry](../hypotheses/REGISTRY.md).
