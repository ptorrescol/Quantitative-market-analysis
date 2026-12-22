# H003: Value

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies that are cheap relative to their book value earn more than expensive ones.

## 1b. Mechanism and its predictions
Investors extrapolate past growth too far, or value companies are riskier in bad times.

1. The other two cheapness measures point the same way (table: variants).
2. If it is a risk premium, value loses more in recessions (table: cuts).

## 2. Source
Fama and French (1992). End of the original sample and publication month used for the
before/after comparison: 1990-12 and 1992-06.

## 3. Signal definition
Book equity (latest public quarter) over current company market value; positive book equity only. Variants: trailing-year earnings, and earnings plus depreciation, over market value.
Accounting data are used only after the report date (protocol section 3).

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Value
signal: bm
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: [HML]
own_factor: HML
uses_accounts: true
published_sample: ["1990-12", "1992-06"]
variants:
  - {label: earnings to price, signal: ep}
  - {label: cash flow to price, signal: cfp}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Earnings to price.
2. Cash flow to price.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
Stale book values; intangibles missing from book equity; financials; one long value cycle (2000-2006).

## Notes
- The factor check that runs just before this test shows the 1990-2016 return of a closely related factor. This is a retest of a known edge, not a discovery.
- HML is built on the same signal, so it is left out of the known factors when the alpha is computed.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: -0.01% a month, t = -0.02. Development -0.05%, t = -0.10. Validation 0.12%.
- Alpha (FF5 + momentum): -0.03%, t = -0.09. Net of costs, investable stocks: -0.21%, t = -0.58.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; not explained by known factors; deflated Sharpe ratio; beats shuffled signals; bootstrap interval above zero; survives a one-month delay; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
