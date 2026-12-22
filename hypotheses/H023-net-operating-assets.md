# H023: Net operating assets

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** registered, not tested yet.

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
- (none)

## Results (filled in after testing)
