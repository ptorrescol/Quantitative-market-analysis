# H018: Post-earnings drift, every stock counted equally

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-25. Verdict: Not supported by new years. See the results at the end.

## 1. Hypothesis
With every stock counted equally, so mostly smaller ones, companies with better earnings surprises
keep earning more than companies with worse ones after the report.

## 1b. Mechanism and its predictions
Investors react too slowly to earnings news, and fewer of them follow small companies.

1. The gap is larger in small and micro stocks than in large ones (table: cuts).
2. It fades as the holding period grows (table: holding_period).

## 2. Source
Bernard and Thomas (1989). Martineau (2022) finds the drift gone in large stocks since 2006 and
recently in the smallest ones too.

## 3. Signal definition
Same as H010: change in quarterly income on the same quarter last year, in units of its usual size.

## 4. Portfolio construction
10 groups on NYSE breakpoints, **equal-weighted**, all stocks, rebalanced monthly, traded one day
after the signal.

## 4b. Specification read by the code
```yaml
edge: Post-earnings drift, equal weight
signal: sue
direction: 1
n_bins: 10
weighting: ew
universe: all
judge: later
needs: [RMW]
uses_accounts: true
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, before costs, **from January 2017 to the last complete month only**. It passes if the
one-sided p-value (Newey-West, 12 lags) is at most 0.05 / 3, because three ideas are judged this
way, which needs a t of about 2.4, and if the average is at least half the 1990-2016 average.
Best possible verdict: "Supported" (protocol 5.8 and 7).

## 6. Declared variants
None. Equal weights and investable stocks are reported for every edge, but never decide.

## 6b. What was seen before
In H010 this version earned 1.19% a month (t = 5.62) in 1990-2016, while the registered one missed. It was picked because it looked good there, so those years are background and
never evidence. The job shows the 1990-2016 number again only to compare sizes. No stock has been
ranked on this signal after 2016 in this project. Published work
that covers part of the later years finds the drift only among the smallest stocks, so the outcome is partly known.

## 7. Power
Nine years are available. If the edge were as strong as in 1990-2016 (yearly Sharpe ratio 1.08) the
expected t is about 3.2 and it would pass most of the time. At half that strength it would usually miss.

## 8. What would falsify it
Missing the primary test, or doing no better than shuffled signals: Not supported by new years.
Alpha below half the raw return: Subsumed. Gone without its few best months, or with harsher
delisting returns: Fragile. If it does not pay after costs in investable stocks it is not tradable.

## 9. Red team list
Bid-ask bounce in cheap stocks; trading costs, which took almost the whole return in 1990-2016;
borrowing fees, not modelled; wrong or missing report dates.

## Notes
- None.

## Amendments
- 2026-12-24, before the later years were opened: the coverage rule counts only stocks listed for at least 36 months, because the earnings surprise needs three years of accounts. Reason and limits are in the [protocol changelog](../docs/TESTING_PROTOCOL.md#changelog). Signal, test and bar are unchanged.

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Not judged. The 2017+ years stayed sealed and no result on them was computed.
- Reason: from March 2022 the share of stocks with this signal was below 75% of its 2015-2016 level, which left 62 complete months. The rule asks for 72.
- Probable cause, not confirmed: the signal needs three years of quarterly accounts, and the many companies listed in 2020 and 2021 did not have them yet.
- The mix of 16 (H019) was sealed for the same reason, because this signal is one of its parts.

Run of 2026-12-25, commit 63022c5, 2017-2025 opened once, with the coverage rule of the amendment above.

- Final exam: **0.34% a month, t = 1.04**, one-sided p = 0.159, needed 0.0167. In 1990-2016 it earned 1.19%, so it also misses half of that.
- After costs, in stocks large enough to trade: -0.01%, t = -0.02. Alpha: 0.21%, t = 1.34.
- Verdict: **Not supported by new years.**
