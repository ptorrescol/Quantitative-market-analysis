# H016: Return seasonality

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Stocks that did well in a given calendar month in past years do well again in that month.

## 1b. Mechanism and its predictions
Recurring flows and recurring company events at the same time of year.

1. It survives when January is left out (table: cuts).
2. It survives control for momentum and size (tables: double_sorts, fama_macbeth).

## 2. Source
Heston and Sadka (2008). End of the original sample and publication month used for the
before/after comparison: 2002-12 and 2008-02.

## 3. Signal definition
Average return in the coming calendar month two, three, four and five years earlier (at least three of the four).
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Return seasonality
signal: season
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: []
timing_specific: true
published_sample: ["2002-12", "2008-02"]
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
January; high turnover; survivorship (needs three years of history); report months (H011).

## Notes
- The signal is about one particular month, so the one-month-delay check is reported but is not a pass rule.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.52% a month, t = 2.05. Development 0.84%, t = 2.83. Validation -0.41%.
- Alpha (FF5 + momentum): 0.58%, t = 1.90. Net of costs, investable stocks: -0.18%, t = -0.80.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; not explained by known factors; deflated Sharpe ratio; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
