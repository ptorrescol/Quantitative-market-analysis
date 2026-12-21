# H009: Net share issuance

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** registered

## 1. Hypothesis
Companies that issue shares earn less than companies that buy them back.

## 1b. Mechanism and its predictions
Managers issue when their shares are expensive and buy back when they are cheap.

1. Both legs contribute: buyers of their own shares beat the average and issuers lag it (table: legs).
2. It survives control for asset growth and value (tables: double_sorts, fama_macbeth).

## 2. Source
Pontiff and Woodgate (2008). End of the original sample and publication month used for the
before/after comparison: 2003-12 and 2008-04.

## 3. Signal definition
Log growth of market value over 12 months minus the log return without dividends, which is the split-adjusted growth in shares.
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Net share issuance
signal: issuance
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: []
published_sample: ["2003-12", "2008-04"]
variants:
  - {label: equal weight, weighting: ew}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Equal weight.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
Many stocks with exactly zero change; stock-paid mergers; overlap with asset growth.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
