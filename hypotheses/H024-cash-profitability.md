# H024: Cash profitability

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: Decayed. See the results at the end.

## 1. Hypothesis
Companies that earn more in cash, for their size, earn higher returns.

## 1b. Mechanism and its predictions
Cash profits last longer than profits on paper, and prices do not fully reflect it.

1. It is at least as strong as gross profitability, H006 (compare).
2. It survives control for size and book-to-market (tables: double_sorts, fama_macbeth).

## 2. Source
Ball, Gerakos, Linnainmaa and Nikolaev (2016). End of the original sample and publication month used for the
before/after comparison: 2014-12 and 2016-07.

## 3. Signal definition
Sales - cost of goods - selling and administrative costs + research spending, minus the yearly growth of
receivables and inventories, plus the growth of payables, over 12 months, divided by total assets.
Missing small items count as zero. Prepaid expenses, deferred revenue and accrued expenses are not
available every quarter and are left out. Financial companies are left out.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Cash profitability
signal: cashprof
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: [RMW]
uses_accounts: true
published_sample: ["2014-12", "2016-07"]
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
Gross profitability (H006) and accruals (H008) under another name.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.77% a month, t = 3.02. 1990-2009: 0.92%, t = 3.05. 2010-2016: 0.35%, t = 0.83.
- Alpha: 0.64%, t = 4.03. After costs: 0.58% a month, t = 2.56.
- Verdict: **Decayed.** Cleared the main bar, then fell to less than half in 2010-2016.
- Checks failed: validation; deflated Sharpe ratio.
