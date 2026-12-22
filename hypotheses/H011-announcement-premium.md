# H011: Earnings-announcement premium

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-21
**Status:** tested on 2026-12-22. Verdict: Decayed. See the results at the end.

## 1. Hypothesis
Stocks expected to report earnings next month beat stocks that are not.

## 1b. Mechanism and its predictions
Attention-driven buying around reports, or a premium for the risk of the news.

1. The extra profit is earned in the days around the reports (table: earnings_window).
2. It is present in large stocks (table: cuts).

## 2. Source
Frazzini and Lamont (2007). End of the original sample and publication month used for the
before/after comparison: 2004-12 and 2007-05.

## 3. Signal definition
1 if the company reported in the same calendar month a year earlier, 0 if it reported only in other months of the past year. Two groups, no quantiles.
Accounting data are used only after the report date (protocol section 3).

## 4. Portfolio construction
Two groups, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Earnings-announcement premium
signal: report_due
direction: 1
n_bins: 10
weighting: vw
universe: all
cut: 0.5
needs: []
uses_accounts: true
timing_specific: true
published_sample: ["2004-12", "2007-05"]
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
Reports moved because of bad news (avoided: last year's month is used); market-wide seasonality of reporting months.

## Notes
- The signal is about one particular month, so the one-month-delay check is reported but is not a pass rule.
- Earlier descriptive work showed the average size, not the direction, of report-day moves (protocol section 2).

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 289264c, 1990-2016, holdout sealed.

- Primary test: 0.41% a month, t = 2.92. Development 0.57%, t = 3.30. Validation -0.03%.
- Alpha (FF5 + momentum): 0.34%, t = 2.90. Net of costs, investable stocks: -0.24%, t = -1.58.
- Verdict: **Decayed**. The only edge to pass the development hurdle. It earned nothing in 2010-2016 and loses money after costs.
- Checks failed: primary hurdle, full sample; validation; deflated Sharpe ratio; pays after costs in investable stocks; not a few firms or one industry.
- "Not a few firms" failed for all 16 edges. It removes the firms that turned out to earn the most, so it lowers any edge. No verdict depends on it.
