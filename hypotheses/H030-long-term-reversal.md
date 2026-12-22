# H030: Long-term reversal

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
The losers of the last few years beat the winners.

## 1b. Mechanism and its predictions
Investors overreact to long runs of good or bad news.

1. It survives control for book-to-market (tables: double_sorts, fama_macbeth).
2. It is stronger on the loser side (table: legs).

## 2. Source
De Bondt and Thaler (1985). End of the original sample and publication month used for the
before/after comparison: 1982-12 and 1985-07.

## 3. Signal definition
Return from five years ago to one year ago. The last year is left out because of momentum.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Long-term reversal
signal: ltrev
direction: -1
n_bins: 10
weighting: vw
universe: all
needs: []
published_sample: ["1982-12", "1985-07"]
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
Value and asset growth under another name; January; small cheap stocks.

## Notes
- The whole test period lies after publication.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Primary test: 0.38% a month, t = 1.19. 1990-2009: 0.48%, t = 1.41. 2010-2016: 0.10%, t = 0.14.
- Alpha: 0.01%, t = 0.03. After costs: 0.12% a month, t = 0.44.
- Verdict: **False (not shown).**
- Checks failed: primary hurdle, development; primary hurdle, full sample; validation; not explained by known factors; deflated Sharpe ratio; bootstrap interval above zero; pays after costs in investable stocks; not a few lucky months; not one lucky year; not a few firms or one industry; survives harsher delisting returns.
