# H040: Factory heat from space

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies whose furnaces run hotter than at the same season of the three years before earn more over the following month
than companies whose furnaces run cooler.

## 1b. Mechanism and its predictions
A blast furnace, a cement kiln or a glass oven at full work is hotter than one at half speed. Satellites have photographed that
heat since the 1980s, but sales are published only after the quarter ends. If few investors look, the price learns it late.

1. Heat follows the sales of the same quarter, which are published later (H041).
2. It is still there when factories are compared with others of the same industry (variant 1), because the news is about
   the company and not only about the price of steel or oil.

## 2. Source
Our own measurement. The closest study we know is by Xue, Zhang and Zhao on 28,236 Chinese factories, where heat predicts sales and
returns. We know of no published test on US factories over this period, so there is no published size to compare with.

## 3. Signal definition
`factory_heat`: how many degrees hotter than usual, averaged over the images of each factory, then over the
company's factories, weighted by the share it owns.

**One image.** Average of the six hottest points within 1.3 km of the factory, minus the median of the 8 km around it,
minus the same number at the same season (45 days around) of the three years before. Only images of the same kind of satellite are
compared. The six points are chosen from winter images of earlier years, never from later ones.

**Which factories.** 1,016 American steel mills, refineries, cement, lime and glass plants from the EPA list. The company is the
listed owner on the day of the image (at least 20%), rebuilt from filings of the time, because the EPA's own column shows
today's owner for every year.

**Timing.** An image counts from 30 days after it was taken, for 120 days. A company needs three images in that time.

Code: `scripts/heat/`, `src/edgetest/factory_heat.py`. The company is matched to its stock by `src/edgetest/company_links.py`.

## 4. Portfolio construction
3 groups with the same number of stocks, equal-weighted, all stocks, rebalanced monthly, traded one day after the signal.
Only about 50 companies a month have a signal. That is too few for tenths, and weighting by size would
make it a test of Exxon and Chevron, whose profit comes from oil wells more than from the refineries we photograph.

## 4b. Specification read by the code
```yaml
edge: Factory heat from space
signal: factory_heat
direction: 1
n_bins: 3
weighting: ew
universe: all
breakpoints: all
min_leg: 10
coverage_among: factory_owner
coverage: factory_heat
variants:
  - {label: inside the industry, signal: factory_heat_within}
  - {label: weighted by size, weighting: vw}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(up to 2009) and in the full sample.

## 6. Declared variants
1. `inside the industry`: each factory compared with the others of its industry in the same month.
2. `weighted by size`: large companies count for more.

Investable stocks are reported for every edge, but never decide.

## 7. Power
Low, and known before the run. Images allow a signal from 1995 on, so development has about 14 years, and each side holds
roughly 15 stocks of related industries. To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.80 in development
and 0.64 up to 2016. The heat itself is a weak measure: output explains about 1% of the yearly changes of one factory
(t = 7.0 over all furnace factories). A miss will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable, which is no evidence either way.

## 9. Red team list
- **A bet on oil or steel prices.** When one industry runs hot, one side fills up with it. Answered by variant 1 and the
  industry stress tests.
- **A few companies.** With 15 stocks on a side, one bankruptcy can move the result. Answered by the checks for
  a few firms, a few months and harsher delisting returns.
- **Factories are only part of the company.** For a pure steel maker the heat is the business, for an oil major it is a small part.
  This adds noise. Exposure is not measured, so it stays open.
- **Owners rebuilt afterwards.** Dates come from filings of the time, but they were put together in 2026. Owners in the 1990s, above all of
  glass plants, are the least certain. A wrong owner adds noise; it does not bring in later knowledge of returns.
- **Factories chosen afterwards.** A factory needs at least five yearly reports to the EPA between 1987 and 2024, so plants that
  closed soon after opening are missing.
- **Industries chosen by us.** Furnace industries were picked because heat followed output there, not because of returns.
- **Could it have been traded?** Until December 2008 the images had to be bought, and the 30 days are our assumption. Results before
  2009 show what the heat was worth, not what anybody could easily have earned.

## Notes
- Fixed without seeing any return: 120 days and three images were chosen by counting companies, so that enough months have ten
  stocks on each side.
- The exam's coverage rule counts only companies whose factories were photographed in the last 400 days (`factory_owner`). Its
  level in 2017 to 2025 never falls below 85% of that of 2015 and 2016, before matching to stocks.

## Amendments
- 2026-12-24, before any result: the links between filers and stocks were corrected, see the [protocol changelog](../docs/TESTING_PROTOCOL.md#changelog). The owners belong to only two broad industries, so without manufacturing too few are left: the check for one industry cannot be completed and will be shown as not run. Signal, test and bar are unchanged.

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, later years sealed.

- Primary test: -0.20% a month, t = -0.83. Up to 2009: -0.39%, t = -1.25. 2010-2016: 0.19%, t = 0.65.
- Alpha (FF5 + momentum): -0.24%, t = -0.80. After costs, in stocks large enough to trade: -0.27%, t = -1.26.
- Verdict: **False (not shown).** The years from 2017 were not opened.
- The version compared inside the industry, 0.16% with t = 0.70, and the one weighted by size, t = -0.64, show nothing either.
- Prediction 1 (heat follows sales): t = 2.94 where 3 was asked, so not shown, but close. See [H041](H041-factory-heat-and-sales.md).
- Prediction 2 did not hold.
- The sample is small: 260 months, and the regression with controls had enough stocks in only 133 of them. This is "not shown", not "shown to be zero".
