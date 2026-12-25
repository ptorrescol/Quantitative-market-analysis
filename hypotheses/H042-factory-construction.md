# H042: New construction around factories, seen from space

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-25
**Status:** tested on 2026-12-25. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies that turned more green ground into buildings, car parks or building sites around their factories this summer earn less over the
following year than companies that built little.

## 1b. Mechanism and its predictions
Companies that invest a lot tend to earn low returns afterwards, probably because managers overspend or because
investors expect too much from growth. The accounts show investment months later, and mix new
buildings with acquisitions and price changes. A satellite sees only the building.

1. Most of the gap comes from the short leg, the builders (table: legs).
2. It is still there when the position is held longer, because a factory takes years to prove itself (table: holding_period).

The opposite is possible: output does grow after building (see section 3), and investors may be slow to notice that. We bet on the
investment effect because it is well documented. A strong result with the other sign will be reported as a miss, not turned around.

## 2. Source
The measurement is our own. The idea that investment predicts low returns: Titman, Wei and Xie (2004), *Capital Investments and
Stock Returns*; Cooper, Gulen and Schill (2008), *Asset Growth and the Cross-Section of Stock Returns*. We know of no published test
with satellite images of factory sites, so there is no published size to compare with.

## 3. Signal definition
`construction`: average over a company's factories of log(1 + hectares newly built on within 300 metres), minus the usual value of
the same satellite tile in the same summer.

**Newly built on.** A point of 30 metres counts if its greenest moment was green in every one of the last four summers and
stayed bare this summer. Only earlier summers are used, so a value never changes later.

**Factories and owners.** About 42,000 factories from the EPA list, 1987 to 2025; 15,800 had a listed owner at some time. The owner is that of 31 October,
rebuilt from filings of the time.

**Timing.** Images of June to September count from 31 October, for at most 400 days.

**Does it measure anything?** Both rules were written down first, and each check was looked at once, without any stock price.
- In 35,579 factories that had not been looked at, output reported to the EPA grew more in the three years after building: t = 17.7
  (limit 3). The link with output of the years before is weaker (t = 6 to 8) but there: growing factories build.
- In 888 listed companies, 2009 to 2021, property, plant and equipment in the accounts grew more from the year before to the
  year after: t = 3.9 (limit 2). There was no clear link with yearly investment spending (t = 0.5) or later sales (t = −0.1).

Code: `scripts/factories/`, `src/edgetest/company_values.py`. The stock is found by `src/edgetest/company_links.py`.

## 4. Portfolio construction
5 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day after the signal. Fifths, because only
500 to 900 companies own factories on the list.

## 4b. Specification read by the code
```yaml
edge: Factory construction from space
signal: construction
direction: -1
n_bins: 5
weighting: vw
universe: all
min_leg: 10
coverage: construction
coverage_among: construction_known
variants:
  - {label: average of three summers, signal: construction_3y}
  - {label: documented owners only, signal: construction_documented}
  - {label: every stock equal, weighting: ew}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(up to 2009) and in the full sample.

## 6. Declared variants
1. `average of three summers`: building over a longer time. At least two of the three summers must be known.
2. `documented owners only`: without owners that were filled in with the help of later filings or are marked as uncertain. In
   the 1990s this leaves few companies in every second year.
3. `every stock equal`: the same groups, equal-weighted.

Investable stocks are reported for every edge, but never decide.

## 7. Power
Data from 1990 on. To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development and 0.58 up to 2016. Our own
test of asset growth (H007) reached t = 0.67, far below that. This measure sees only American factories with chemicals to report. So a miss is
likely even if the idea is right, and will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable, which is no evidence either way.

## 9. Red team list
- **Asset growth in disguise** (H007). Answered by the alphas and the Fama-MacBeth controls, which include it.
- **Region, not company.** A booming city builds around every factory. The usual value of the satellite tile is taken out, but a tile is 180 km wide.
- **The neighbour builds, not the factory.** 300 metres around the reported coordinates can include other sites. This adds noise.
- **Nothing to build on.** Factories in dense cities have no green ground left, so the signal sees mostly rural and suburban sites.
- **Most factories build nothing** in a given summer. Between them the ranking depends on their region, so the low group is less
  clearly defined than the high one.
- **Owners rebuilt afterwards.** Some gaps between two filings were filled with the later one, and end dates use later filings.
  Answered by variant 2. In a test on 1,016 plants with checked owners, 92% to 97% of the matches were right, and in the 1990s only about half of
  the listed plants were found.
- **Factories chosen afterwards.** A factory must have reported at least five years between 1987 and 2024.
- **Two image archives.** Values from 2022 on come from another source. In 2021, where both exist, they correlate at 0.92 with the same average.
- **Could it have been traded?** Until December 2008 the images had to be bought. Results before 2009 show what the information
  was worth, not what anybody could easily have earned.

## Notes
- The result of H007 (asset growth, not shown) was known when this was written. No return of this signal was.
- The measure was chosen on 14 of 342 satellite tiles, by its link with output. Those tiles are left out of the 35,579 factories above.
- A second idea was measured and dropped before registration: the wastewater that factories report follows their output (t = 4.4) but not the
  sales of their owners (t = −0.5 and 0.5).

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, later years sealed.

- Primary test: -0.13% a month, t = -1.06. Up to 2009: -0.20%, t = -1.36. 2010-2016: 0.08%, t = 0.52.
- Alpha (FF5 + momentum): -0.18%, t = -1.37. After costs, in stocks large enough to trade: -0.21%, t = -1.74.
- Verdict: **False (not shown).** The years from 2017 were not opened.
- The three variants show nothing either: t = -0.73, -0.54 and 0.23.
- Prediction 1 did not hold: the builders did not do worse than the average stock, they did slightly better (0.12% a month, t = 1.56).
- Prediction 2 has nothing to hold on to, because there is no gap to keep.
