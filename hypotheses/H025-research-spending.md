# H025: Research spending

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Among companies that report research spending, those that spend more relative to their market value earn more.

## 1b. Mechanism and its predictions
Research is booked as a cost, so companies that invest in it look less profitable than they are.

1. It is stronger among stocks that fell before (table: double_sorts, momentum).
2. It survives inside industries (table: double_sorts, industry).

## 2. Source
Chan, Lakonishok and Sougiannis (2001). End of the original sample and publication month used for the
before/after comparison: 1995-12 and 2001-12.

## 3. Signal definition
Research spending of the last four quarters divided by market value. Only companies that report a positive amount.

## 4. Portfolio construction
5 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Research spending
signal: research
direction: 1
n_bins: 5
weighting: vw
universe: all
needs: []
uses_accounts: true
published_sample: ["1995-12", "2001-12"]
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
None. Equal weights and investable stocks are reported for every edge, but never decide.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable, which is no evidence either way.

## 9. Red team list
Low prices rather than research, since market value is below the line; a few industries; many companies report it only once a year and drop out.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.83% a month, t = 2.34. 1990-2009: 0.93%, t = 2.07. 2010-2016: 0.54%, t = 1.20.
- Alpha: 0.93%, t = 3.12. After costs: 0.50% a month, t = 1.62.
- Verdict: **False (not shown).** Known factors do not explain it, but the main bar was missed.
- Checks failed: primary hurdle, development; primary hurdle, full sample; deflated Sharpe ratio; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry.
