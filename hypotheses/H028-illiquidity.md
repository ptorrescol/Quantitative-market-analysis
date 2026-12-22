# H028: Hard-to-trade stocks

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Stocks whose price moves more for each dollar traded earn more.

## 1b. Mechanism and its predictions
Investors ask for a higher return to hold what is hard to sell.

1. It is stronger in small stocks (table: cuts).
2. It is weaker after 2001, when trading became cheaper (tables: cuts by decade, publication).

## 2. Source
Amihud (2002). End of the original sample and publication month used for the
before/after comparison: 1997-12 and 2002-01.

## 3. Signal definition
Average of daily |return| / dollars traded over 12 months, at least 200 days. Nasdaq volume is divided
by 2 until January 2001, by 1.8 for the rest of 2001 and by 1.6 in 2002-2003, because dealers' trades were
counted twice.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Hard-to-trade stocks
signal: illiq
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: []
published_sample: ["1997-12", "2002-01"]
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
Size under another name; costs are highest in exactly these stocks.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.31% a month, t = 1.19. 1990-2009: 0.39%, t = 1.15. 2010-2016: 0.10%, t = 0.36.
- Alpha: 0.18%, t = 2.07. After costs: 0.24% a month, t = 1.16.
- Verdict: **False (not shown).**
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; Fama-MacBeth with controls; deflated Sharpe ratio; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
