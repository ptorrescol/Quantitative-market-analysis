# H058: Quiet rewriting

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** registered

## 1. Hypothesis
Rewriting that the company's numbers do not explain is followed by lower returns.

## 1b. Mechanism and its predictions
A merger, a crash or a boom rewrites a report, and everybody saw it. A report that changes while the numbers stay calm says
something the numbers do not show yet.

1. It survives control for asset growth and momentum better than H056 does (table: fama_macbeth).
2. Most of the gap comes from the short leg (table: legs).

## 2. Source
Our own version of Cohen, Malloy and Nguyen (2020). End of the original sample and publication month used for the
before/after comparison: 2014-12 and 2020-03.

## 3. Signal definition
`rewrite_quiet`: each month, the rank of `rewrite_own` (H056) minus what the ranks of five things explain in a regression
across stocks: length of the report, size of the change in assets, size of the past year's return, size of the return on equity, and
company size. The first three "size of" are without the sign.

**Text.** EDGAR-CORPUS (Loukas and others 2021): annual reports (10-K, 10-K405, 10-KT) filed from 1993 to mid 2021, cut
into sections. Compared are business, risks, property, lawsuits, management's discussion and market risk, without
numbers. Only sections found in both years count, a section that the archive broke off in one year is left out, and at
least half of each report must be comparable. Code: `scripts/reports/`, `src/edgetest/report_changes.py`.

**Timing.** A report counts from the day after it was filed until the next one, for at most 400 days. If the newest
report cannot be compared, the stock has no signal.

**Which stock.** Compustat's SEC number, or the company name that CRSP used on the day of the filing. Links that disagree
are dropped, and a company has one filer at a time. Code: `src/edgetest/company_links.py`.

## 4. Portfolio construction
5 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Fifths as in the paper, because not every stock has a report that can be compared.

## 4b. Specification read by the code
```yaml
edge: Quiet rewriting
signal: rewrite_quiet
direction: -1
n_bins: 5
weighting: vw
universe: all
min_leg: 10
published_sample: ["2014-12", "2020-03"]
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(up to 2009) and in the full sample.

## 6. Declared variants
None. Equal weights and investable stocks are reported for every edge, but never decide.

## 7. Power
Electronic filing became compulsory in 1996, so the first comparisons are from 1996 and 1997. That leaves about 13 years of
development. To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.83 there, and about 0.67 in the 20 years to 2016. The paper's
result is a Sharpe ratio of about 0.84. At half that strength we would expect t of about 1.5 and miss the hurdle: that result will be
read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable, which is no evidence either way.

## 9. Red team list
- **The archive, not the company.** See H055. This signal is the most exposed, because a cutting error is by nature not
  explained by the numbers.
- **H056 under another name.** The two overlap by construction. If both pass, they count as one finding.

## Notes
- The archive ends with reports filed in mid 2021. The final exam needs 72 complete months from 2017 on, so 2017 onwards stays
  locked for this edge unless later reports are added in the same format before the run.

## Amendments
- 2026-12-24, before any result: reports of an old operating company that keeps filing after a reorganisation no longer wipe out those of its listed parent. Signal, test and bar are unchanged.

## Results (filled in after testing)
