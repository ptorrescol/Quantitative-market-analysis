# H007: Asset growth

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies that grew their assets fastest earn less afterwards.

## 1b. Mechanism and its predictions
Managers overinvest and investors overreact to growth, or low discount rates cause both investment and low returns.

1. It is stronger in small, hard-to-trade stocks if it is mispricing (table: cuts).
2. It weakens after publication (table: publication).

## 2. Source
Cooper, Gulen and Schill (2008). End of the original sample and publication month used for the
before/after comparison: 2003-06 and 2008-08.

## 3. Signal definition
Total assets over total assets four quarters earlier, minus one.
Accounting data are used only after the report date (protocol section 3).

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Asset growth
signal: inv
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: [CMA]
own_factor: CMA
uses_accounts: true
published_sample: ["2003-06", "2008-08"]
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
Mergers; microcaps; overlap with share issuance.

## Notes
- The factor check that runs just before this test shows the 1990-2016 return of a closely related factor. This is a retest of a known edge, not a discovery.
- CMA is built on the same signal, so it is left out of the known factors when the alpha is computed.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.15% a month, t = 0.67. Development 0.23%, t = 0.86. Validation -0.09%.
- Alpha (FF5 + momentum): 0.07%, t = 0.50. Net of costs, investable stocks: 0.05%, t = 0.22.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; not explained by known factors; deflated Sharpe ratio; beats shuffled signals; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
