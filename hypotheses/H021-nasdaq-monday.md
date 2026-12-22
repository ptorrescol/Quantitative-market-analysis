# H021: Nasdaq: Monday's open to Monday's close

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
The Nasdaq rises more between the open and the close on Mondays than on other days.

## 1b. Mechanism and its predictions
Selling pressure from the weekend is absorbed at Monday's open and prices recover during the day.

1. The Monday average is above zero after the cost of one round trip (table: money).
2. It is stronger when the market is volatile (table: cuts).

## 2. Source
No paper: a claim often heard among traders.

## 3. Signal definition
Our own Nasdaq index: common stocks listed on the Nasdaq at the end of the month before, weighted by
yesterday's market value. A stock's opening price is used only if the stock traded and the price lies
between the day's low and high. A month counts only if such prices cover at least 90% of the index on
average, so the test starts when opening prices do.

## 4. Portfolio construction
Average open-to-close return of the month's Mondays minus that of its other days. Mondays without
trading are skipped.

## 4b. Specification read by the code
```yaml
edge: "Nasdaq: Monday's open to Monday's close"
kind: timing
strategy: monday
index: nasdaq
prior_exposure: calendar
variants:
  - {label: QQQ fund, index: QQQ fund}
```

## 5. Primary test (exactly one)
Average Monday minus average other day, open to close, one number per month, Newey-West t-statistic
with 12 lags. Hurdle: t ≥ 3 in development (to 2009) and in the full sample.

## 6. Declared variants
1. The QQQ fund, which tracks the Nasdaq-100, from its first month. If it is not found in the data it is not counted.

## 6b. What was seen before
Average market returns by weekday, month and turn of the month were looked at for all years, 2017
onwards included, before the rules existed (protocol section 2). Returns were seen from close to close, not from the open. So the best verdict for now is "Open":
"Real" also needs data from January 2026 onwards.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled calendars: False. Validation or holdout below half of
development: Decayed. Gone without its ten best months or without any one year: Fragile.
Fewer than 120 months in development or 60 in validation: Not testable.

## 9. Red team list
Unreliable Monday opening prices, which would also affect H020; one round trip for one day of return.

## Notes
- The index without its ten largest stocks is reported as a check, never as a result.
- The cost check asks whether Mondays alone earn money after costs.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: −0.047% a day, t = −1.37. 1992-2009: −0.067%, t = −1.49. 2010-2016: 0.003%, t = 0.09.
- Alpha: −0.50%, t = −3.46. After costs: −2.96% a month, t = −4.41.
- Verdict: **False (not shown).** The unit is % a day. Mondays from open to close were no better than other days. QQQ, second version: t = 0.22.
- Checks failed: primary hurdle, development; primary hurdle, full sample; deflated Sharpe ratio; beats shuffled signals; bootstrap interval above zero; pays after costs, on its own; not a few lucky months; not one lucky year.
