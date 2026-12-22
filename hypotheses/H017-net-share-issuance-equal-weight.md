# H017: Net share issuance, every stock counted equally

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-22. Verdict: Not supported by new years. See the results at the end.

## 1. Hypothesis
With every stock counted equally, so mostly smaller ones, companies that issue shares earn less
than companies that buy them back.

## 1b. Mechanism and its predictions
Managers issue when their shares are expensive and buy back when they are cheap. Smaller stocks
are followed by fewer investors and are harder to short, so the mispricing lasts longer.

1. The gap is larger in small and micro stocks than in large ones (table: cuts).
2. The short leg (issuers) contributes more than the long leg (table: legs).

## 2. Source
Pontiff and Woodgate (2008). The idea of counting every stock equally comes from our own first batch (H009).

## 3. Signal definition
Same as H009: log growth of market value over 12 months minus the log return without dividends.

## 4. Portfolio construction
10 groups on NYSE breakpoints, **equal-weighted**, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Net share issuance, equal weight
signal: issuance
direction: -1
n_bins: 10
weighting: ew
universe: all
judge: later
needs: []
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, before costs, **from January 2017 to the last complete month only**. It passes if the
one-sided p-value (Newey-West, 12 lags) is at most 0.05 / 3, because three ideas are judged this
way, which needs a t of about 2.4, and if the average is at least half the 1990-2016 average.
Best possible verdict: "Supported" (protocol 5.8 and 7).

## 6. Declared variants
None. Equal weights and investable stocks are reported for every edge, but never decide.

## 6b. What was seen before
In H009 this version earned 1.06% a month (t = 3.73) in 1990-2016, while the registered one missed. It was picked because it looked good there, so those years are background and
never evidence. The job shows the 1990-2016 number again only to compare sizes. No stock has been
ranked on this signal after 2016 in this project.

## 7. Power
Nine years are available. If the edge were as strong as in 1990-2016 (yearly Sharpe ratio 0.80) the
expected t is about 2.4, so the chance of passing is about one half. A winner picked after the fact is
usually weaker. A miss means "not shown".

## 8. What would falsify it
Missing the primary test, or doing no better than shuffled signals: Not supported by new years.
Alpha below half the raw return: Subsumed. Gone without its few best months, or with harsher
delisting returns: Fragile. If it does not pay after costs in investable stocks it is not tradable.

## 9. Red team list
Bid-ask bounce, which inflates equal-weighted returns of cheap stocks; borrowing fees for small
issuers, which are not modelled; stock-paid mergers; overlap with asset growth.

## Notes
- None.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 2017-2025 opened once.

- 2017 to 2025, the only years that decide: 1.27% a month, t = 1.62, one-sided p = 0.065. Needed 0.0167 or less.
- Alpha 1.06%, t = 2.50. After costs in stocks large enough to trade: 0.31%, t = 0.57.
- The average did not shrink (1.06% in 1990-2016), but it swings too much to tell from luck: about -48% in 2020 and +57% in 2022, adding up monthly returns.
- Verdict: **Not supported by new years.** Checks failed: the main one, returns after costs, and harsher delisting returns (t = 1.59, needs 2).
