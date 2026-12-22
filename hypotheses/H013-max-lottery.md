# H013: Lottery stocks (MAX)

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Stocks with a very large one-day gain last month earn less afterwards.

## 1b. Mechanism and its predictions
Investors overpay for lottery-like payoffs.

1. It is stronger in small stocks (table: cuts).
2. Most of the profit comes from the short leg (table: legs).

## 2. Source
Bali, Cakici and Whitelaw (2011). End of the original sample and publication month used for the
before/after comparison: 2005-12 and 2011-02.

## 3. Signal definition
Largest daily return of the formation month (at least 15 days).
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Lottery stocks (MAX)
signal: max1
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: []
published_sample: ["2005-12", "2011-02"]
variants:
  - {label: average of five largest days, signal: max5}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Average of five largest days.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
Short-term reversal; idiosyncratic volatility (H012) in disguise; hard-to-borrow stocks.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.29% a month, t = 0.66. Development 0.30%, t = 0.51. Validation 0.27%.
- Alpha (FF5 + momentum): 0.03%, t = 0.15. Net of costs, investable stocks: -0.40%, t = -0.86.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; Fama-MacBeth with controls; deflated Sharpe ratio; bootstrap interval above zero; survives a one-month delay; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
