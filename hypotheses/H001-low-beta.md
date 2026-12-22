# H001: Low beta

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
After removing market exposure, stocks with low beta earn more than stocks with high beta.

## 1b. Mechanism and its predictions
Leverage limits: investors who cannot borrow buy high-beta stocks instead, which makes them too expensive.

1. The low-beta leg contributes a positive hedged return, and so does shorting the high-beta leg (table: legs).
2. The gap is present among large stocks too, because leverage limits do not depend on size (table: cuts).

## 2. Source
Frazzini and Pedersen (2014); Black (1972). End of the original sample and publication month used for the
before/after comparison: 2012-03 and 2014-01.

## 3. Signal definition
Slope of monthly returns on the value-weighted market over 60 months (at least 24). Returns tested are hedged: stock return minus beta times the market's return above cash.
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Low beta
signal: beta
direction: -1
n_bins: 10
weighting: vw
universe: all
ret: fwd_ret_skip_hedged
needs: []
published_sample: ["2012-03", "2014-01"]
variants:
  - {label: quintiles, n_bins: 5}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Quintiles.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
Beta estimated with error; noise in the hedge; financing costs of leverage, which are not modelled.

## Notes
- The daily outlier table is not produced, because the hedged return exists only by month.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 1.01% a month, t = 2.09. Development 0.47%, t = 0.80. Validation 2.56%.
- Alpha (FF5 + momentum): -0.31%, t = -0.89. Net of costs, investable stocks: 0.76%, t = 1.66.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero). The measured betas were more extreme than the ones that followed, so the hedge held too much of the market: the hedged portfolio still moved with it (slope 0.67), and part of the return is market return. CAPM alpha is 0.60% (t = 1.41).
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; Fama-MacBeth with controls; deflated Sharpe ratio; pays after costs in investable stocks; not one lucky year; not a few firms or one industry.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
