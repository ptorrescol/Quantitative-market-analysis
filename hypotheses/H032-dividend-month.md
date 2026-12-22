# H032: Dividend month

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: Decayed. See the results at the end.

## 1. Hypothesis
Stocks earn more in months in which a dividend is due.

## 1b. Mechanism and its predictions
Investors who want the dividend buy before it, and that pushes the price up.

1. It is stronger in small stocks (table: cuts).
2. It is gone or reversed when the signal is one month late (table: timing).

## 2. Source
Hartzmark and Solomon (2013). End of the original sample and publication month used for the
before/after comparison: 2011-12 and 2013-09.

## 3. Signal definition
Among companies that paid an ordinary dividend in the last 12 months: 1 if they went ex-dividend 12 months before
the coming month, or both 3 and 6 months before it, otherwise 0. Companies paying in more than 6 of the last
12 months are left out. Declared dividends are not used.

## 4. Portfolio construction
Two groups: a dividend is due, against other dividend payers. Value-weighted, all stocks, rebalanced monthly, traded
one day after the signal. A month counts only if both sides hold at least 5 stocks.

## 4b. Specification read by the code
```yaml
edge: Dividend month
signal: dividend_due
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: []
cut: 0.5
min_leg: 5
timing_specific: true
coverage: size
published_sample: ["2011-12", "2013-09"]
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
Costs, because the groups change every month; earnings reports in the same months; the first trading day of the
month is missed because of the one-day delay.

## Notes
- The signal is about one particular month, so the one-month-delay check is reported but is not a pass rule.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.29% a month, t = 4.88. 1990-2009: 0.38%, t = 5.64. 2010-2016: 0.04%, t = 0.49.
- Alpha: 0.28%, t = 4.87. After costs: −0.28% a month, t = −2.79.
- Verdict: **Decayed.** Cleared the main bar, then earned almost nothing in 2010-2016. It loses money after costs.
- Checks failed: validation; pays after costs in investable stocks; not a few firms or one industry.
