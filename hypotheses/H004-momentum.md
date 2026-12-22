# H004: Momentum 12-1

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Stocks that rose most over the past year, skipping the latest month, keep beating those that fell most.

## 1b. Mechanism and its predictions
Investors react too slowly to news.

1. It decays within a year of formation (table: holding_period).
2. It loses badly when the market rebounds, so losses cluster in few months (tables: outliers, cuts).

## 2. Source
Jegadeesh and Titman (1993). End of the original sample and publication month used for the
before/after comparison: 1989-12 and 1993-03.

## 3. Signal definition
Compounded return of months t-11 to t-1, where t is the formation month.
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Momentum 12-1
signal: mom
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: [MOM]
own_factor: MOM
published_sample: ["1989-12", "1993-03"]
variants:
  - {label: equal weight, weighting: ew}
  - {label: quintiles, n_bins: 5}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Equal weight.
2. Quintiles.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
Crash risk (2009); high turnover; the short leg; microcaps.

## Notes
- The factor check that runs just before this test shows the 1990-2016 return of a closely related factor. This is a retest of a known edge, not a discovery.
- MOM is built on the same signal, so it is left out of the known factors when the alpha is computed.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.83% a month, t = 1.69. Development 0.90%, t = 1.42. Validation 0.62%.
- Alpha (FF5 + momentum): 1.04%, t = 1.88. Net of costs, investable stocks: 0.52%, t = 1.32.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; deflated Sharpe ratio; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
