# H022: Nasdaq: hold it only at night

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
The Nasdaq earns more from the close to the next open than from the open to the close.

## 1b. Mechanism and its predictions
Different investors trade at the open and near the close. Those who buy at the open push prices up
overnight, and the rise is partly given back during the day.

1. The return during the day is close to zero or negative (table: money).
2. The gap is present on every weekday (table: by_weekday).

## 2. Source
Lou, Polk and Skouras (2019) for single stocks. No original sample dates are used, because this is a test on an index.

## 3. Signal definition
Our own Nasdaq index: common stocks listed on the Nasdaq at the end of the month before, weighted by
yesterday's market value. A stock's opening price is used only if the stock traded and the price lies
between the day's low and high. A month counts only if such prices cover at least 90% of the index on
average, so the test starts when opening prices do.

## 4. Portfolio construction
Close to next open, every trading day, against open to close.

## 4b. Specification read by the code
```yaml
edge: "Nasdaq: hold it only at night"
kind: timing
strategy: night
index: nasdaq
variants:
  - {label: QQQ fund, index: QQQ fund}
```

## 5. Primary test (exactly one)
Monthly compounded return at night minus the monthly compounded return during the day, before costs,
Newey-West t-statistic with 12 lags. Hurdle: t ≥ 3 in development (to 2009) and in the full sample.

## 6. Declared variants
1. The QQQ fund, which tracks the Nasdaq-100, from its first month. If it is not found in the data it is not counted.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled calendars: False. Validation or holdout below half of
development: Decayed. Gone without its ten best months or without any one year: Fragile.
Fewer than 120 months in development or 60 in validation: Not testable.

## 9. Red team list
Opening prices that are too high because few shares trade there; one round trip every day.

## Notes
- The index without its ten largest stocks is reported as a check, never as a result.
- The cost check compares the strategy, after costs, with always holding.
- The descriptive work never split a day into night and day, so there is no prior exposure.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 1.04% a month, t = 1.71. 1992-2009: 1.24%, t = 1.48. 2010-2016: 0.54%, t = 1.80.
- Alpha: 0.62%, t = 2.03. After costs: −14.76% a month, t = −4.14.
- Verdict: **False (not shown).** Nights did beat days, but not surely enough, and trading twice a day costs far more than the gain. QQQ, second version: 1.73%, t = 2.41, and also a loss after costs.
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; deflated Sharpe ratio; bootstrap interval above zero; pays after costs, against always holding; not a few lucky months; not one lucky year.
