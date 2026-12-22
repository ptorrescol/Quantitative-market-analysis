# H020: Nasdaq: Monday's open to Friday's close

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Owning the Nasdaq from the first open to the last close of each week, and cash over the weekend, earns
more than owning it all the time.

## 1b. Mechanism and its predictions
Bad news tends to come out at weekends, so prices open lower on Monday than they closed on Friday.

1. The average return from the last close of a week to the next open is below the cash rate (table: money).
2. The gap is larger when the market is volatile (table: cuts).

## 2. Source
The weekend effect: French (1980). Later work finds it gone after 1975 or after 1987, measured from close to close.

## 3. Signal definition
Our own Nasdaq index: common stocks listed on the Nasdaq at the end of the month before, weighted by
yesterday's market value. A stock's opening price is used only if the stock traded and the price lies
between the day's low and high. A month counts only if such prices cover at least 90% of the index on
average, so the test starts when opening prices do.

## 4. Portfolio construction
Holding from the open of the first trading day of a week to the close of the last one. Interest is earned
over the weekend. The alternative is holding the same index all the time.

## 4b. Specification read by the code
```yaml
edge: "Nasdaq: Monday's open to Friday's close"
kind: timing
strategy: weekend_off
index: nasdaq
prior_exposure: calendar
variants:
  - {label: QQQ fund, index: QQQ fund}
```

## 5. Primary test (exactly one)
Monthly return of the strategy minus the monthly return of always holding, before costs, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in development (to 2009) and in the full sample. The only
difference between the two is the weekend.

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
Unreliable opening prices; opening prices nobody could trade at in size; one round trip a week.

## Notes
- "Buy Monday, sell Friday" is read as Monday's open to Friday's close. This reading is an assumption.
- The index without its ten largest stocks is reported as a check, never as a result.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: −0.07% a month, t = −0.55. 1992-2009: −0.03%, t = −0.16. 2010-2016: −0.18%, t = −0.98.
- Alpha: −0.02%, t = −0.22. After costs: −3.11% a month, t = −4.30.
- Verdict: **False (not shown).** Skipping the weekend did not beat holding all the time. QQQ, second version: -0.15%, t = -1.13. The test starts in mid 1992, the first year with enough opening prices.
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; deflated Sharpe ratio; beats shuffled signals; bootstrap interval above zero; pays after costs, against always holding; not a few lucky months; not one lucky year.
