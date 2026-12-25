# H009: Net share issuance

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies that issue shares earn less than companies that buy them back.

## 1b. Mechanism and its predictions
Managers issue when their shares are expensive and buy back when they are cheap.

1. Both legs contribute: buyers of their own shares beat the average and issuers lag it (table: legs).
2. It survives control for asset growth and value (tables: double_sorts, fama_macbeth).

## 2. Source
Pontiff and Woodgate (2008). End of the original sample and publication month used for the
before/after comparison: 2003-12 and 2008-04.

## 3. Signal definition
Log growth of market value over 12 months minus the log return without dividends, which is the split-adjusted growth in shares.
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Net share issuance
signal: issuance
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: []
published_sample: ["2003-12", "2008-04"]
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
Many stocks with exactly zero change; stock-paid mergers; overlap with asset growth.

## Notes
- None.

## Amendments
- 2026-12-24: its 2017–2025 result was written to the private results by mistake, see the [protocol changelog](../docs/TESTING_PROTOCOL.md#changelog). The verdict rests on 1990–2016 and does not change.

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.34% a month, t = 1.56. Development 0.44%, t = 1.58. Validation 0.07%.
- Alpha (FF5 + momentum): 0.20%, t = 1.40. Net of costs, investable stocks: 0.25%, t = 1.16.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; not explained by known factors; deflated Sharpe ratio; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
