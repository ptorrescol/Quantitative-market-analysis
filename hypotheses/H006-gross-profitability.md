# H006: Gross profitability

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies with high gross profit relative to assets earn more.

## 1b. Mechanism and its predictions
Investors underprice durable profitability.

1. It is stronger after controlling for value, because profitable companies look expensive (table: double_sorts).
2. It holds within industries (table: double_sorts).

## 2. Source
Novy-Marx (2013). End of the original sample and publication month used for the
before/after comparison: 2010-12 and 2013-04.

## 3. Signal definition
Trailing-year sales minus cost of goods sold, over total assets.
Accounting data are used only after the report date (protocol section 3).

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Gross profitability
signal: gp
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: [RMW]
uses_accounts: true
published_sample: ["2010-12", "2013-04"]
variants:
  - {label: operating profitability, signal: op}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Operating profitability.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
Industry bets (financials have no gross profit); reporting dates; overlap with the profitability factor.

## Notes
- The factor check that runs just before this test shows the 1990-2016 return of a closely related factor. This is a retest of a known edge, not a discovery.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.47% a month, t = 1.85. Development 0.60%, t = 2.02. Validation 0.10%.
- Alpha (FF5 + momentum): 0.46%, t = 3.40. Net of costs, investable stocks: 0.34%, t = 1.30.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; deflated Sharpe ratio; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
