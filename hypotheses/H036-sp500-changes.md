# H036: S&P 500 changes

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: Not testable. See the results at the end.

## 1. Hypothesis
After a change of the index, removed stocks earn more than added ones.

## 1b. Mechanism and its predictions
Index funds must buy what is added and sell what is removed, whatever the price. The push fades afterwards.

1. Both legs contribute (table: legs).
2. It is stronger in the first months after the change (table: holding_period).

## 2. Source
Greenwood and Sammon (2025), who find that the jump on joining has almost gone. No before/after comparison is made.

## 3. Signal definition
1 if the stock left the S&P 500 in the last 12 months and still trades, 0 if it joined in the last 12 months.
Dated by the day of the change. If both happened, the latest counts.

## 4. Portfolio construction
Two groups: removed in the last 12 months, against added in the last 12 months. Equal-weighted, all stocks, rebalanced monthly, traded
one day after the signal. A month counts only if both sides hold at least 5 stocks.

## 4b. Specification read by the code
```yaml
edge: S&P 500 changes
signal: index_change
direction: 1
n_bins: 10
weighting: ew
universe: all
needs: []
cut: 0.5
min_leg: 5
prior_exposure: sp500_index_effect
coverage: size
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
None. Equal weights and investable stocks are reported for every edge, but never decide.

## 6b. What was seen before
Average returns around additions and removals were looked at by decade for all years, 2017 onwards included,
from 20 days before to 60 days after (protocol section 2). So the best verdict for now is "Open": "Real" also
needs data from January 2026 onwards.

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
Few stocks; removed companies are often in trouble, so failures and value matter; announcement dates are not in
the data, so the first jump cannot be tested.

## Notes
- Equal weights, because one large company would otherwise decide the result.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 1.09% a month, t = 1.82. until 2009: 1.80%, t = 2.59. 2010-2016: −0.47%, t = −0.58.
- Alpha: 0.91%, t = 1.87. After costs: 0.19% a month, t = 0.36.
- Verdict: **Not testable.** Only 8 stocks on the smaller side in the median month; the rule asks for 10. This is no evidence either way.
- Checks failed: enough data; primary hurdle, development; primary hurdle, full sample; validation; not explained by known factors; Fama-MacBeth with controls; deflated Sharpe ratio; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
