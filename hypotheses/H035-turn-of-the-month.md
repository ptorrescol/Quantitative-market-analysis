# H035: Turn of the month

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Stocks earn more on the last trading day of a month and the first three of the next than on other days.

## 1b. Mechanism and its predictions
Salaries, pensions and funds put money into the market around the end of the month.

1. It is present in every decade (table: cuts).
2. It does not depend on the turn of the year (table: cuts, January excluded).

## 2. Source
McConnell and Xu (2008). End of the original sample and publication month used for the
before/after comparison: 2005-12 and 2008-03.

## 3. Signal definition
Our own market index: all common stocks weighted by yesterday's market value, close to close.

## 4. Portfolio construction
Average return of the four days minus the average of the other days of the month, one number per month.

## 4b. Specification read by the code
```yaml
edge: Turn of the month
kind: timing
strategy: turn_of_month
index: market
prior_exposure: calendar
published_sample: ["2005-12", "2008-03"]
```

## 5. Primary test (exactly one)
Average turn day minus average other day, Newey-West t-statistic with 12 lags. Hurdle: t ≥ 3 in
development (1990-2009) and in the full sample.

## 6. Declared variants
None.

## 6b. What was seen before
Average market returns by weekday, month and turn of the month were looked at for all years, 2017
onwards included, before the rules existed (protocol section 2).  So the best verdict for now is "Open":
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
Very well known, so it may be traded away; one round trip a month; the turn of the year.

## Notes
- The cost check compares owning the market only on these four days, after costs, with always holding it.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.064% a day, t = 2.05. 1990-2009: 0.079%, t = 2.09. 2010-2016: 0.020%, t = 0.39.
- Alpha: 0.18%, t = 1.70. After costs: −0.77% a month, t = −3.12.
- Verdict: **False (not shown).** The unit is % a day.
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; deflated Sharpe ratio; beats shuffled signals; pays after costs, against always holding; not a few lucky months; not one lucky year.
