# H### — <edge name>

> Commit this file **before** running anything on real data.
> After the first real-data run, this file is frozen. Corrections go in the
> "Amendments" section with a date and reason; the original text stays.

**Registered:** YYYY-MM-DD
**Status:** registered | development | validation | holdout opened | verdict

## 1. Hypothesis
One or two sentences: what predicts what, and in which direction.

## 1b. Mechanism and its predictions
Why should this edge exist (risk premium, behavioural mispricing, limits to
arbitrage, microstructure)? List at least two testable predictions that follow
from that reason and that differ from the main hypothesis (protocol 5.5 f).
1.
2.

## 2. Source
Original paper(s), their sample period, publication year, and the effect size
they reported (long–short return per month and t-statistic).

## 3. Signal definition
- Exact formula, with field names.
- Data sources and point-in-time availability rule.
- Lookback window and update frequency.

## 4. Portfolio construction
- Universe (default: protocol section 3, both "all" and "investable").
- Sort: deciles / quintiles on NYSE breakpoints.
- Weighting: value-weighted (primary) and equal-weighted.
- Rebalancing frequency and holding period.
- Implementation lag.

## 5. Primary test (exactly one)
- Statistic: e.g. value-weighted D10–D1 monthly return, Newey–West t-stat.
- Hurdle: |t| ≥ 3.0 and predicted sign.
- Expected sign: + / −

## 6. Declared variants (maximum 5)
Each variant counts as a separate trial in the registry.
1.
2.

## 7. Power
Expected Sharpe ratio from the literature, years available in each split, and
the resulting expected t-statistic. State the smallest effect detectable.

## 8. What would falsify it
Concrete outcomes that lead to a "False", "Subsumed" or "Decayed" verdict.

## 9. Red team list
Every way this edge could be fake (microcaps, bid–ask bounce, look-ahead in a
field, survivorship, a few extreme days, one industry, a bigger known effect,
etc.). After testing, answer each item with the test that rules it out, or
mark it open (protocol 5.5 g).

## Amendments
- (none)

## Results (filled in after testing)
Link to the results summary, the verdict, and the commits of each run.
