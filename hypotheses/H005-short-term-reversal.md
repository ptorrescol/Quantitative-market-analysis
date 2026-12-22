# H005: Short-term reversal

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Last month's losers beat last month's winners in the following month.

## 1b. Mechanism and its predictions
Payment for providing liquidity to hurried sellers and buyers.

1. It is stronger when market volatility is high (table: cuts).
2. It dies after costs, because it trades almost everything every month (table: costs).

## 2. Source
Jegadeesh (1990). End of the original sample and publication month used for the
before/after comparison: 1987-12 and 1990-07.

## 3. Signal definition
Return of the formation month.
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Short-term reversal
signal: rev
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: [STREV]
timing_specific: true
published_sample: ["1987-12", "1990-07"]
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
Bid-ask bounce (reduced by trading one day later); costs; microcaps.

## Notes
- The factor check that runs just before this test shows the 1990-2016 return of a closely related factor. This is a retest of a known edge, not a discovery.
- The signal is about one particular month, so the one-month-delay check is reported but is not a pass rule.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: -0.16% a month, t = -0.62. Development -0.25%, t = -0.80. Validation 0.12%.
- Alpha (FF5 + momentum): -0.12%, t = -0.41. Net of costs, investable stocks: -0.96%, t = -3.02.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; deflated Sharpe ratio; beats shuffled signals; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
