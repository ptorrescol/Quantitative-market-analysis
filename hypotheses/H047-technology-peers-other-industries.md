# H047: Technology peers in other industries

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
A stock follows its technology peers even when they belong to other industries: a car maker follows the chip makers whose technology it shares.

## 1b. Mechanism and its predictions
Analysts and funds are organised by industry. A link that crosses industries falls between two desks, so its news travels slowly.

1. It survives control for the stock's own industry and its own last month (table: double_sorts).
2. Its correlation with industry momentum (H015) and industry leaders (H031) is low (all_long_short, compared with the recorded series).

## 2. Source
Lee, Sun, Wang and Zhang (2019), *Technological links and predictable returns*. Sample 1963 to 2012. Best minus worst
tenth: 1.17% a month (t = 5.47) with every stock counted equally, 0.69% (t = 3.19) weighted by size, before costs.
This version, without peers of the same industry, is our own. The paper reports that its result differs from industry momentum.

## 3. Signal definition
`tech_peers_outside`: like H045 (broad classes), but peers in the same two-digit SIC industry are left out. Companies
without a known industry code get no signal and are not peers here.

**The map.** Each company is described by the technology groups of the patents granted to it in the last
five full calendar years, at least five patents. A patent counts once, shared equally among its groups.
Closeness of two companies is the cosine between their descriptions. The map drawn at the end of December is
used for the next twelve months, so every patent on it was public. At least ten peers with a return are needed. Financial companies and shares
under $1 are left out, both as stocks to trade and as peers. All share classes of a company count as one company.

**Final exam.** Its coverage rule counts non-financial companies of $1 or more that have been listed for five
years, because younger ones often cannot be on the map yet.

**Data.** Patents matched to CRSP companies by Kogan, Papanikolaou, Seru and Stoffman (2017), version of
September 2026, which covers grants to the end of 2025. Built by `scripts/build_patents.py`; code in
`src/edgetest/inventions.py`.

## 4. Portfolio construction
10 groups on NYSE breakpoints, equal weights, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights, to change one thing at a time compared with H045.

## 4b. Specification read by the code
```yaml
edge: Technology peers in other industries
signal: tech_peers_outside
direction: 1
n_bins: 10
weighting: ew
universe: all
coverage_among: tech_eligible
needs: [MOM]
timing_specific: true
published_sample: ["2012-12", "2019-06"]
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
None. The other weighting and investable stocks are reported for every edge, but never decide.

## 7. Power
No paper has tested this exact version, and leaving out the closest peers may weaken it. The equal-weight result of Lee et al. is a yearly Sharpe ratio of about 0.77. If it still held in full, we would expect
t of about 3.5 in development and 4.0 in 1990-2016. At half that strength we would expect about 2.0 and miss the hurdle:
that result will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
- **Industry codes that are too narrow.** Two companies in one real industry can have different SIC codes. Partly answered by the double sort within 12 broad industries.
- **Momentum or last month's own return in disguise.** Answered by double sorts and Fama-MacBeth controls.
- **Stale prices of small stocks.** Answered by the investable version.
- **Classification made later.** The patent classes used here (CPC) began in 2013. Older patents were given their
  classes afterwards, by people who knew how technology had developed, and part of the later ones was revised too: health
  informatics, a class that to our knowledge dates from 2018, appears on patents from 1994, while machine learning (2019)
  appears on none before 2019. Such knowledge could make old links look clearer than they were. No version with the classes
  of the day could be obtained, so this stays open.
- **Matching made later.** Patents were matched to companies in 2026. A company is on the map only while it is listed.
- **Costs.** A signal that changes every month trades most of the portfolio every month. That is what sank industry leaders (H031).

## Notes
- Before registering, the map was checked without any stock return: Merck's closest companies are Bristol-Myers, Pfizer and Lilly,
  Exxon's is Chevron. Two maps drawn from different patents, 2006-2010 and 2011-2015, share more than four of a company's
  ten closest companies; chance would give 0.1.
- Published results covering 2017 to early 2021 were known when this was written. No result of ours was.
- The signal is about one particular month, so the one-month-delay check is reported but is not a pass rule.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, later years sealed.

- Primary test: 0.67% a month, t = 2.10. Up to 2009: 0.92%, t = 2.26. 2010-2016: -0.04%, t = -0.16.
- Alpha (FF5 + momentum): 0.77%, t = 2.16. After costs, in stocks large enough to trade: -0.46%, t = -1.29.
- Verdict: **False (not shown).** The years from 2017 were not opened.
- Prediction 1 held: inside groups with the same last month 0.65% (t = 2.75), inside industries 0.52% (t = 2.68).
- Prediction 2 did not hold: the correlation is 0.41 with industry leaders (H031) and 0.34 with industry momentum (H015). That is not low.
- As with H045, nothing is left after 2009.
