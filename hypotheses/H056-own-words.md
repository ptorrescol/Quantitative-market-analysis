# H056: Rewritten in their own words

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
The same as H055, but counting only words that are the company's own, not text that many companies copy.

## 1b. Mechanism and its predictions
New rules make everybody add the same paragraphs. That says nothing about one company. What is left after taking it out is what
the company itself chose to add or to drop.

1. It predicts better than plain rewriting: a higher t-statistic than H055 (scorecard).
2. Most of the gap comes from the short leg (table: legs).

## 2. Source
Our own version of Cohen, Malloy and Nguyen (2020). End of the original sample and publication month used for the
before/after comparison: 2014-12 and 2020-03.

## 3. Signal definition
`rewrite_own`: the average of two shares, own words added (of the new report) and own words removed (of the old one). A word
is kept if a run of 5 words around it is anywhere in the other report. An added or removed word is not the company's own
if a run of 8 words around it was already used in three or more other filings made earlier, since January of the year before.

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
edge: Rewritten in their own words
signal: rewrite_own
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
- **The archive, not the company.** See H055.
- **Small and unusual companies** write more of their own text. Answered by the size groups and the double sorts.
- **H055 under another name.** The two overlap by construction. If both pass, they count as one finding.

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

- Primary test: 0.03% a month, t = 0.18. Up to 2009: 0.12%, t = 0.42. 2010-2016: -0.14%, t = -1.07.
- Alpha (FF5 + momentum): -0.09%, t = -0.66. After costs, in stocks large enough to trade: -0.01%, t = -0.06.
- Verdict: **False (not shown).** The years from 2017 were not opened.
- Prediction 1 did not hold: it is weaker than plain rewriting (H055, t = 0.91).
- Prediction 2 held in direction only: the short side gives 0.10%, t = 0.85.
- With every stock counted equally: 0.48% a month (t = 2.18). In stocks large enough to trade: 0.30% (t = 1.63). Reported only.
