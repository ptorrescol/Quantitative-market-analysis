# H048: Technology peers over a year

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Stocks whose technology peers rose over the past year keep beating stocks whose peers fell. This is the version meant to be tradable, because it changes slowly.

## 1b. Mechanism and its predictions
A new technology lifts the companies that own it over months, not days, and investors underestimate how far it spreads.

1. It fades slowly: held for three months it keeps most of its monthly return (table: holding_period).
2. It survives control for the stock's own momentum (tables: double_sorts, fama_macbeth).

## 2. Source
S&P Global (August 2021), *Technology Momentum: Peer Networks from Patents*. December 2010 to February 2021, before costs:
5.2% a year in the Russell 3000, but only 2.3% in the Russell 1000 and nothing significant in its larger half. Their signal
also divides by the peers' risk and ranks inside sectors; ours does neither.

## 3. Signal definition
`tech_peers_year`: return of the technology peers (broad classes, as in H045) over the last twelve months without the latest one,
weighted by closeness.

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
5 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Size weights and five groups, because this version is meant for stocks that can be traded.

## 4b. Specification read by the code
```yaml
edge: Technology peers over a year
signal: tech_peers_year
direction: 1
n_bins: 5
weighting: vw
universe: all
coverage_among: tech_eligible
needs: [MOM]
published_sample: ["2021-02", "2021-08"]
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
None. The other weighting and investable stocks are reported for every edge, but never decide.

## 7. Power
The published yearly Sharpe-like ratio is 0.97 in all stocks and 0.51 in large ones. At 0.51 we would expect t of about 2.3 in
development and 2.6 in 1990-2016, and miss the hurdle even if the edge is real. That result will be read as "not shown".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
- **Momentum in disguise**, the main danger: a stock and its peers rise together. Answered by the alpha with the momentum factor, the double sort on momentum and the Fama-MacBeth controls.
- **Industry momentum in disguise** (H015, which failed). Answered by the double sort within industries.
- **One technology boom** (1998-2000). Answered by leaving out one year and one industry at a time.
- **Classification made later.** The patent classes used here (CPC) began in 2013. Older patents were given their
  classes afterwards, by people who knew how technology had developed, and part of the later ones was revised too: health
  informatics, a class that to our knowledge dates from 2018, appears on patents from 1994, while machine learning (2019)
  appears on none before 2019. Such knowledge could make old links look clearer than they were. No version with the classes
  of the day could be obtained, so this stays open.
- **Matching made later.** Patents were matched to companies in 2026. A company is on the map only while it is listed.
- **Costs.** Lower than for H045 to H047, because a yearly return changes slowly. The after-cost check decides.

## Notes
- Before registering, the map was checked without any stock return: Merck's closest companies are Bristol-Myers, Pfizer and Lilly,
  Exxon's is Chevron. Two maps drawn from different patents, 2006-2010 and 2011-2015, share more than four of a company's
  ten closest companies; chance would give 0.1.
- Published results covering 2017 to early 2021 were known when this was written. No result of ours was.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, later years sealed.

- Primary test: 0.50% a month, t = 1.84. Up to 2009: 0.50%, t = 1.38. 2010-2016: 0.52%, t = 1.93.
- Alpha (FF5 + momentum): 0.02%, t = 0.11. After costs, in stocks large enough to trade: 0.35%, t = 1.30.
- Verdict: **False (not shown).** The years from 2017 were not opened.
- Known factors explain all of it: alpha 0.02%, t = 0.11.
- Prediction 1 did not hold: kept for six months, the return falls to 0.18% a month.
- Prediction 2 held in these tables: inside groups with the same momentum 0.43% (t = 2.36), and t = 2.64 in the regression with controls. The alpha above still leaves nothing.
