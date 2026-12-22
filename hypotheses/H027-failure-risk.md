# H027: Risk of failure

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies close to failing earn less, not more.

## 1b. Mechanism and its predictions
Investors overpay for companies in trouble, and those stocks are hard to short.

1. Most of the gap comes from the short leg (table: legs).
2. It is stronger in small stocks (table: cuts).

## 2. Source
Campbell, Hilscher and Szilagyi (2008). End of the original sample and publication month used for the
before/after comparison: 2003-12 and 2008-12.

## 3. Signal definition
The published 12-month formula: -20.264 income + 1.416 debt - 7.129 past excess return + 1.411 volatility
- 0.045 relative size - 2.132 cash + 0.075 market-to-book - 0.058 log price (capped at $15). Inputs are
limited to their 5th and 95th percentile each month. Excess returns are against our market, not the S&P 500.
Stocks under $1 are left out.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Risk of failure
signal: distress
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: [RMW]
uses_accounts: true
published_sample: ["2003-12", "2008-12"]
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
Momentum, volatility and profitability combined under another name; missing delisting returns; borrowing fees.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.75% a month, t = 1.53. 1990-2009: 0.98%, t = 1.66. 2010-2016: 0.10%, t = 0.13.
- Alpha: 0.38%, t = 1.63. After costs: 0.12% a month, t = 0.32.
- Verdict: **False (not shown).**
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; not explained by known factors; deflated Sharpe ratio; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
