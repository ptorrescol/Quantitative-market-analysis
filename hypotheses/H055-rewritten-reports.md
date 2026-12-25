# H055: Rewritten reports

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: False (not shown). See the results at the end.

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
- 2026-12-24, before any result: the links between filers and stocks were corrected, see the [protocol changelog](../docs/TESTING_PROTOCOL.md#changelog). Signal, test and bar are unchanged.
- 2026-12-24, before any return was seen for this edge. Reports filed from mid 2021 to mid 2024 were added from a second source,
  PleIAs/SEC (https://huggingface.co/datasets/PleIAs/SEC, CC0), which holds the whole text of each report. They are cut into the same sections by
  `scripts/reports/later.py`. On 250 reports whose sections are known, 98% to 100% of the sections that the archive itself had not broken off came out right. This source gives no filing
  date, so `scripts/reports/dates.py` works it out from the SEC's film numbers and the signature dates. In a test on 2020 reports, whose
  dates are known, the day was right for 92% and the month for 98%. A report sent in the evening counts from that evening; the SEC dates
  it the next day. Amended reports (10-K/A) are left out. The signal, the comparison and all rules stay as they were. Rows for reports filed
  before 19 February 2021 are unchanged. In later 2021 rows only the part that counts as own words moves, by at most 0.03, because more
  reports are known by then. The period from 2017 on can now have the 72 months the final exam asks for.
- Known gaps of that source: 16% of the 5,289 companies that reported in both 2019 and 2020 are not in it at all, for no visible reason (Nvidia and
  Home Depot, for example), and there is no report between 16 December 2022 and 8 January 2023. If too few stocks are left, the final exam ends earlier or stays closed, as protocol 5.8 says.
- A blank-check company that has merged with a real business counts as a rewritten report. That follows the rule as registered. Such
  pairs are about 2% of the 2022 comparisons but most of its lowest 1%. This was seen before any return, and nothing was changed for it.

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, later years sealed.

- Primary test: 0.17% a month, t = 0.91. Up to 2009: 0.32%, t = 1.22. 2010-2016: -0.13%, t = -0.94.
- Alpha (FF5 + momentum): 0.10%, t = 0.72. After costs, in stocks large enough to trade: 0.11%, t = 0.61.
- Verdict: **False (not shown).** The years from 2017 were not opened.
- The version with only the first three months after the report gives -0.49%, t = -1.16.
- The published 0.56% a month (t = 3.75) does not come out of our data and rules.
- Prediction 1 held in direction only: 0.13% of the 0.17% comes from the rewriters, t = 1.32.
- Prediction 2 held in direction only: kept for a year it still gives 0.18% a month, t = 0.92.
- With every stock counted equally: 0.55% a month (t = 2.80), and 0.51% after costs in 2010-2016 (t = 3.18). In stocks large enough to trade: 0.34% (t = 1.89), or 0.22% after costs (t = 1.21). Reported only: equal weights do not decide here.
