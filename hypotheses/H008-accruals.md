# H008: Accruals

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies whose earnings exceed their cash flow earn less afterwards.

## 1b. Mechanism and its predictions
Investors focus on earnings and miss that the non-cash part does not last.

1. It fades after publication (table: publication).
2. The profit is concentrated around later earnings reports, when investors learn (table: earnings_window).

## 2. Source
Sloan (1996), with the cash-flow measure of Hribar and Collins (2002). End of the original sample and publication month used for the
before/after comparison: 1991-12 and 1996-07.

## 3. Signal definition
Trailing-year income before extraordinary items minus operating cash flow, over average total assets.
Accounting data are used only after the report date (protocol section 3).

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Accruals
signal: accruals
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: [RMW, CMA]
uses_accounts: true
published_sample: ["1991-12", "1996-07"]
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
Cash-flow items derived from year-to-date figures; financials; overlap with asset growth.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.74% a month, t = 2.72. Development 0.89%, t = 2.51. Validation 0.33%.
- Alpha (FF5 + momentum): 0.94%, t = 3.80. Net of costs, investable stocks: 0.54%, t = 2.32.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero). Closest to surviving: passes the alpha, Fama-MacBeth, delay and cost checks, and misses the primary hurdle and validation.
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; deflated Sharpe ratio; not a few firms or one industry.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
