# Results

50 ideas tested on US stocks, in three batches. **None stands today.** The best one,
[net operating assets](SECOND_BATCH.md#the-one-that-passed), passed every check and then
[failed a harder test](THIRD_BATCH.md#the-attack-on-net-operating-assets).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/funnel-dark.svg">
  <img alt="Edges left after each step: 47 tested on 1990–2016, 8 strong enough, 3 still there in 2010–2016, 2 after costs and stress tests, 1 on the locked years and none after a last attack." src="figures/funnel-light.svg">
</picture>

The other three ideas came from my own earlier results, so only the years from 2017 can judge them. None
held there.

| Batch | What was tested | What came out |
|---|---|---|
| [First](FIRST_BATCH.md) | 16 famous edges, such as value, size and momentum | none passed |
| [Second](SECOND_BATCH.md) | 20 ideas: company accounts, prices, calendar rules and follow-ups | one passed, and was broken later |
| [Third](THIRD_BATCH.md) | 14 ideas from unusual data, such as satellite images, patents and price charts, and an attack on the edge that had passed | none passed |

**[Signals built from scratch](BUILT_FROM_SCRATCH.md)** tells the story of the ideas that needed their own data, from the heat of factories to a map of patents, with pictures.

## The numbers behind the pages

| File | What it holds |
|---|---|
| [`scorecard.csv`](scorecard.csv), [`scorecard_second_batch.csv`](scorecard_second_batch.csv), [`scorecard_third_batch.csv`](scorecard_third_batch.csv) | returns, t-statistics and verdict of every edge |
| [`net_operating_assets.csv`](net_operating_assets.csv), [`net_operating_assets_stress.csv`](net_operating_assets_stress.csv) | the best edge, period by period and under attack |
| [`locked_years.csv`](locked_years.csv) | the five ideas opened on 2017–2025 |
| [`factor_check.csv`](factor_check.csv), [`factor_check_2017_onwards.csv`](factor_check_2017_onwards.csv) | my factors against the published ones |
| [`steel_mills.csv`](steel_mills.csv), [`heat_check.csv`](heat_check.csv), [`oil_tanks.csv`](oil_tanks.csv) | the charts about factory heat and oil tanks |

`python scripts/make_figures.py` and `python scripts/make_pictures.py` redraw every chart and table from these files. Every test ever run, including
secondary versions, is in the [registry](../hypotheses/REGISTRY.md).
