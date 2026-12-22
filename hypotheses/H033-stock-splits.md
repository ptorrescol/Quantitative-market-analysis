# H033: Stock splits

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies that split their shares keep doing well for a year.

## 1b. Mechanism and its predictions
Managers split when they expect good results, and investors react too slowly.

1. It survives control for momentum (tables: double_sorts, fama_macbeth).
2. It is smaller in large stocks (table: cuts).

## 2. Source
Ikenberry, Rankine and Stice (1996). End of the original sample and publication month used for the
before/after comparison: 1990-12 and 1996-09.

## 3. Signal definition
1 if the company split in the last 12 months, with at least five new shares for every four old ones, otherwise 0.
Dated by the day the split took effect, not by its announcement.

## 4. Portfolio construction
Two groups: split in the last 12 months, against all other stocks. Value-weighted, all stocks, rebalanced monthly, traded
one day after the signal. A month counts only if both sides hold at least 5 stocks.
Size is controlled for in the double sorts and regressions.

## 4b. Specification read by the code
```yaml
edge: Stock splits
signal: recent_split
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: []
cut: 0.5
min_leg: 5
coverage: size
published_sample: ["1990-12", "1996-09"]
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
Momentum under another name; splits have become rare, so recent years have few cases.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.10% a month, t = 0.54. 1990-2009: 0.10%, t = 0.45. 2010-2016: 0.10%, t = 0.32.
- Alpha: 0.24%, t = 1.60. After costs: 0.05% a month, t = 0.25.
- Verdict: **False (not shown).**
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; Fama-MacBeth with controls; deflated Sharpe ratio; beats shuffled signals; bootstrap interval above zero; survives a one-month delay; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
