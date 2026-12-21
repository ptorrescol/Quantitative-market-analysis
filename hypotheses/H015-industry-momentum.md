# H015: Industry momentum

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** registered

## 1. Hypothesis
Stocks in industries that rose over the past six months keep beating stocks in industries that fell.

## 1b. Mechanism and its predictions
News spreads slowly across companies of one industry.

1. It is strongest in the first month and decays (table: holding_period).
2. It survives control for the stock's own momentum (tables: double_sorts, fama_macbeth).

## 2. Source
Moskowitz and Grinblatt (1999). End of the original sample and publication month used for the
before/after comparison: 1995-07 and 1999-08.

## 3. Signal definition
Value-weighted return of the stock's two-digit SIC industry over the last six months, formation month included; at least five stocks. SIC codes, because GICS starts only in 1999.
Prices up to the last trading day of the formation month.

## 4. Portfolio construction
5 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Industry momentum
signal: indmom
direction: 1
n_bins: 5
weighting: vw
universe: all
needs: [MOM]
published_sample: ["1995-07", "1999-08"]
variants:
  - {label: three groups, n_bins: 3}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Three groups.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
Few independent bets; one industry (energy, technology); stock momentum in disguise.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
