# H010: Post-earnings drift

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
After surprisingly good earnings a stock keeps rising, and after bad earnings it keeps falling.

## 1b. Mechanism and its predictions
Investors underreact to what one quarter says about the next.

1. It is stronger in small stocks (table: cuts).
2. It is gone when the position is held for 12 months (table: holding_period).

## 2. Source
Bernard and Thomas (1989). End of the original sample and publication month used for the
before/after comparison: 1986-12 and 1989-12.

## 3. Signal definition
Quarterly income minus the same quarter a year earlier, over the standard deviation of the last eight such changes (at least six). Used for 92 days after the report becomes usable.
Accounting data are used only after the report date (protocol section 3).

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Post-earnings drift
signal: sue
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: [RMW]
uses_accounts: true
published_sample: ["1986-12", "1989-12"]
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
Report-date errors; price jump on the report day (excluded: data are usable the day after and traded one day later still); microcaps; costs.

## Notes
- Earlier descriptive work showed that price moves on report days grew over time, including after 2016. It did not show direction or drift (protocol section 2).

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.44% a month, t = 2.07. Development 0.51%, t = 1.87. Validation 0.22%.
- Alpha (FF5 + momentum): 0.20%, t = 1.23. Net of costs, investable stocks: 0.29%, t = 1.36.
- Verdict: **False** (hurdle missed: not shown, which is not the same as shown to be zero).
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; not explained by known factors; deflated Sharpe ratio; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
