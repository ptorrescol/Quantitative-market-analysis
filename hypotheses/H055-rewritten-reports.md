# H055: Rewritten reports

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** registered

## 1. Hypothesis
Companies that rewrite their annual report earn less over the following year than companies that repeat last year's.

## 1b. Mechanism and its predictions
Lawyers and managers reuse last year's text unless something forces a change, and that is more often bad news than good.
Investors do not compare the two versions, so the price reacts late.

1. Most of the gap comes from the short leg, the rewriters (table: legs).
2. It is still there when the position is held longer, because the news comes out slowly (table: holding_period).

## 2. Source
Cohen, Malloy and Nguyen (2020), *Lazy Prices*. Sample 1995 to 2014, fifths, annual and quarterly reports, held three months:
0.56% a month weighted by size (t = 3.75) with this measure, before costs. Later evidence disagrees: Research Affiliates (2026) finds
about 2.9% a year between thirds of the 1,000 largest companies, 1995 to 2025; Dead Signals Lab finds t = 0.88 in S&P 500
stocks, 2009 to 2026, and a loss after costs. End of the original sample and publication month (first working paper version was
public earlier) used for the before/after comparison: 2014-12 and 2020-03.

## 3. Signal definition
`rewrite`: one minus the share of different words that both reports have in common (Jaccard), without filler words.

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
edge: Rewritten reports
signal: rewrite
direction: -1
n_bins: 5
weighting: vw
universe: all
min_leg: 10
variants:
  - {label: first three months, signal: rewrite_fresh, min_leg: 10}
published_sample: ["2014-12", "2020-03"]
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(up to 2009) and in the full sample.

## 6. Declared variants
1. `first three months`: the signal counts only for 92 days after the filing, as in the paper. Months with fewer than
   10 stocks on a side are left out.

Equal weights and investable stocks are reported for every edge, but never decide.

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
- **The archive, not the company.** By hand, about a fifth of the highest scores of a first version came from badly cut
  sections. The rules in section 3 were added for that, before any return was seen. Some of it is left, and it adds noise.
- **Mergers and fast growth.** They rewrite reports and are known to predict low returns (H007, H023). Answered by H058,
  the alphas and the Fama-MacBeth controls.
- **Everybody rewrites at once** after a new rule. Answered by H056.
- **Annual reports only.** The paper also uses quarterly ones, so this test sees less news and later.

## Notes
- The archive ends with reports filed in mid 2021. The final exam needs 72 complete months from 2017 on, so 2017 onwards stays
  locked for this edge unless later reports are added in the same format before the run.

## Amendments
- 2026-12-24, before any result: reports of an old operating company that keeps filing after a reorganisation no longer wipe out those of its listed parent. Signal, test and bar are unchanged.

## Results (filled in after testing)
