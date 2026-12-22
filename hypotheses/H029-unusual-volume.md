# H029: Unusual trading volume

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: Decayed. See the results at the end.

## 1. Hypothesis
Stocks with a sudden jump in volume earn more the month after.

## 1b. Mechanism and its predictions
A burst of trading makes a stock visible, and new buyers arrive afterwards.

1. It fades within a few months (table: holding_period).
2. It is stronger in small stocks (table: cuts).

## 2. Source
Gervais, Kaniel and Mingelgrin (2001). End of the original sample and publication month used for the
before/after comparison: 1996-12 and 2001-06.

## 3. Signal definition
Share of the company traded per day over the last 5 trading days, divided by the average of the 45 days before.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Unusual trading volume
signal: volume_jump
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: []
timing_specific: true
published_sample: ["1996-12", "2001-06"]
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
Earnings news; last month's return; costs, because it trades a lot.

## Notes
- The signal is about one particular month, so the one-month-delay check is reported but is not a pass rule.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.47% a month, t = 3.32. 1990-2009: 0.66%, t = 4.28. 2010-2016: −0.08%, t = −0.33.
- Alpha: 0.49%, t = 3.29. After costs: −0.58% a month, t = −2.95.
- Verdict: **Decayed.** Cleared the main bar, then earned nothing in 2010-2016. It loses money after costs.
- Checks failed: validation; deflated Sharpe ratio; pays after costs in investable stocks; not a few lucky months.
