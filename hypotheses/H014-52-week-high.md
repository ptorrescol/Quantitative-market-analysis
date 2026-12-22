# H014: 52-week high

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Stocks close to their 52-week high beat stocks far below it.

## 1b. Mechanism and its predictions
Investors use the high as an anchor and react too little to good news near it.

1. It does not reverse at 12 months (table: holding_period).
2. It survives control for 12-1 momentum (tables: double_sorts, fama_macbeth).

## 2. Source
George and Hwang (2004). End of the original sample and publication month used for the
before/after comparison: 2001-12 and 2004-10.

## 3. Signal definition
Split-adjusted closing price over its highest close of the last 252 trading days (at least 200).
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: 52-week high
signal: hi52
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: [MOM]
published_sample: ["2001-12", "2004-10"]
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
Momentum in disguise; crash risk (2009); low-priced losers in the short leg.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.06% a month, t = 0.10. Development 0.04%, t = 0.06. Validation 0.10%.
- Alpha (FF5 + momentum): -0.34%, t = -0.94. Net of costs, investable stocks: -0.49%, t = -1.09.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero). In 34 of 324 months the top group was empty because many stocks were exactly at their high. With fifths no month is missing and the result is the same (t = 0.44).
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; Fama-MacBeth with controls; deflated Sharpe ratio; beats shuffled signals; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
