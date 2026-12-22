# H012: Idiosyncratic volatility

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Stocks with high volatility of their own earn less than calm stocks.

## 1b. Mechanism and its predictions
Lottery preference together with limits on short selling.

1. Most of the profit comes from the short leg (table: legs).
2. It weakens once last month's largest daily return is controlled for (compare H013 in the correlation table).

## 2. Source
Ang, Hodrick, Xing and Zhang (2006). End of the original sample and publication month used for the
before/after comparison: 2000-12 and 2006-02.

## 3. Signal definition
Standard deviation of daily returns around the market line over the formation month (at least 15 days). The original uses three factors; we use the market only.
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Idiosyncratic volatility
signal: ivol
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: []
published_sample: ["2000-12", "2006-02"]
variants:
  - {label: equal weight, weighting: ew}
  - {label: investable stocks, universe: investable}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Equal weight.
2. Investable stocks.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
Short-term reversal; hard-to-borrow stocks; microcaps; missing delisting returns.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.47% a month, t = 1.03. Development 0.54%, t = 0.90. Validation 0.28%.
- Alpha (FF5 + momentum): 0.05%, t = 0.22. Net of costs, investable stocks: -0.36%, t = -0.87.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; Fama-MacBeth with controls; deflated Sharpe ratio; bootstrap interval above zero; survives a one-month delay; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
