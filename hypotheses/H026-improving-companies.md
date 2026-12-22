# H026: Improving companies (F-score)

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Among cheap companies, those with improving accounts beat those getting worse.

## 1b. Mechanism and its predictions
Cheap companies are neglected, so good news in their accounts is noticed late.

1. It is stronger in small stocks (table: cuts).
2. Both legs contribute (table: legs).

## 2. Source
Piotroski (2000). End of the original sample and publication month used for the
before/after comparison: 1996-12 and 2000-12.

## 3. Signal definition
Nine signs, one point each: positive income; positive operating cash flow; cash flow above income; higher
return on assets; lower long-term debt to assets; higher current ratio; higher gross margin; higher sales to
assets, all against one year earlier; and no growth in shares over 12 months. Only the cheapest fifth of
stocks by book-to-market (NYSE breakpoints), and only with all nine known.

## 4. Portfolio construction
Two groups: score 7 to 9, against score 0 to 3. Value-weighted, all stocks, rebalanced monthly, traded
one day after the signal. A month counts only if both sides hold at least 5 stocks.

## 4b. Specification read by the code
```yaml
edge: Improving companies (F-score)
signal: improving
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: [HML, RMW]
uses_accounts: true
cut: 0.5
min_leg: 5
coverage: noa
published_sample: ["1996-12", "2000-12"]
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
Few companies qualify; failing companies that are never bought in time.

## Notes
- The groups are wider than in the paper (8-9 against 0-1), so that both sides hold enough stocks.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.61% a month, t = 1.20. 1990-2009: 0.57%, t = 0.86. 2010-2016: 0.73%, t = 1.56.
- Alpha: 0.12%, t = 0.35. After costs: −0.07% a month, t = −0.11.
- Verdict: **False (not shown).**
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; deflated Sharpe ratio; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
