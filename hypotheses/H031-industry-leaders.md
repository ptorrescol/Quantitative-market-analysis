# H031: Industry leaders

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** registered, not tested yet.

## 1. Hypothesis
Small companies follow the big ones of their industry with a delay.

## 1b. Mechanism and its predictions
News about an industry reaches the prices of small, less followed companies later.

1. It fades quickly when held longer (table: holding_period).
2. It survives control for the stock's own last month (table: double_sorts, reversal).

## 2. Source
Hou (2007). End of the original sample and publication month used for the
before/after comparison: 2001-12 and 2007-07.

## 3. Signal definition
Last month's value-weighted return of the largest 30% of companies in the same two-digit SIC industry, given to
its smallest 30%. At least three leaders.

## 4. Portfolio construction
5 groups, value-weighted, only the smallest 30% of each industry, rebalanced monthly, traded one day after the
signal. Breakpoints use all these stocks, because few of them are on the NYSE.

## 4b. Specification read by the code
```yaml
edge: Industry leaders
signal: leaders
direction: 1
n_bins: 5
weighting: vw
universe: all
needs: [MOM]
breakpoints: all
timing_specific: true
coverage: size
published_sample: ["2001-12", "2007-07"]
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
Industry momentum (H015), which failed; stale prices of small stocks.

## Notes
- The signal is about one particular month, so the one-month-delay check is reported but is not a pass rule.

## Amendments
- (none)

## Results (filled in after testing)
