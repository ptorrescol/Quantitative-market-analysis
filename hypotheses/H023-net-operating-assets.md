# H023: Net operating assets

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: Real and tradable. See the results at the end.

## 1. Hypothesis
Companies whose balance sheet has swollen earn less.

## 1b. Mechanism and its predictions
Investors look at profits and overlook that they have not turned into cash.

1. It survives control for asset growth (tables: double_sorts, fama_macbeth).
2. Most of the gap comes from the short leg (table: legs).

## 2. Source
Hirshleifer, Hou, Teoh and Zhang (2004). End of the original sample and publication month used for the
before/after comparison: 2002-12 and 2004-12.

## 3. Signal definition
Debt + minority interest + preferred stock + common equity - cash, divided by total assets one year earlier.
This equals operating assets minus operating debts. Financial companies are left out.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Net operating assets
signal: noa
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: [CMA]
uses_accounts: true
published_sample: ["2002-12", "2004-12"]
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
None. Equal weights and investable stocks are reported for every edge, but never decide.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable, which is no evidence either way.

## 9. Red team list
Asset growth (H007) and accruals (H008) under another name; acquisitions.

## Notes
- None.

## Amendments
- 2026-12-24: further attempts to break it are [written down](../docs/STRESS_TESTS.md) and wait for the next run. They can lower the verdict, not raise it.

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, then 2017-2025 opened once.

- Primary test, 1990-2016: 0.73% a month, t = 4.02. 1990-2009: 0.84%, t = 3.72. 2010-2016: 0.42%, t = 1.74.
- Final exam, 2017 to 2025, opened once: **0.99% a month, t = 4.23**, one-sided p = 0.001. After costs in stocks large enough to trade: 0.90%, t = 4.29.
- All years: 0.79%, t = 5.32. Alpha (FF5 + momentum): 0.81%, t = 5.36. After costs in stocks large enough to trade: 0.68%, t = 4.68.
- Verdict: **Real and tradable.** All registered checks passed. It also survives the strictest correction for 59 tests (57 run and two waiting).
- Prediction 1 held: inside groups with similar asset growth it still earns 0.47% a month, t = 4.51.
- Prediction 2 did not hold: the long side (0.47%) gives more than the short side (0.32%), so the reason written in 1b is only partly supported.
- Weak points: (a) most of the profit comes from technology companies; without them it earns 0.46% over 1990-2025, t = 3.62. (b) With every stock counted equally, the 2017-2025 result is 0.54%, t = 1.60, and only 0.18% with five groups. (c) Costs leave out commissions, price impact and borrowing fees. (d) Accounts with a missing debt item count that item as zero; the effect was not tested.
