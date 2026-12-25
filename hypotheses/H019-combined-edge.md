# H019: One edge made of all 16

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-22
**Status:** tested on 2026-12-25. Verdict: Not supported by new years. See the results at the end.

## 1. Hypothesis
Mixing the 16 edges of the first batch, each in the direction first predicted, earns money after costs.

## 1b. Mechanism and its predictions
If the edges are real but weak, and their risks are partly unrelated, the risks cancel and the average
return stays. If they are noise, the mix is noise.

1. The mix has a higher Sharpe ratio than its average member in 1990-2016 (background).
2. The predicted directions matter: turning families upside down gives less (check: shuffled signals).

## 2. Source
Our own first batch, H001 to H016. Losers are included, because keeping the winners would look good by construction.

## 3. Signal definition
None of its own. Members use their registered first versions, in investable stocks and after costs.

## 4. Portfolio construction
Ten families with equal risk, and equal risk inside each family. Risk is the volatility of the 36 months
before each month, so nothing from the month itself is used. Weights add up to one. Costs are the sum of
the members' costs; trades that would cancel between members are not netted, so costs are overstated.
Small costs of moving money between members are not counted.

## 4b. Specification read by the code
```yaml
edge: One edge made of all 16
kind: mix
judge: later
needs: [HML, RMW, CMA, MOM, STREV]
families:
  Value: [H003]
  Momentum: [H004, H014, H015]
  Reversal: [H005]
  Size: [H002]
  Low beta: [H001]
  Quality: [H006, H008]
  Growth and issuance: [H007, H009]
  Earnings news: [H010, H011]
  Lottery: [H012, H013]
  Seasonality: [H016]
```

## 5. Primary test (exactly one)
Mean monthly return of the mix, after costs, **from January 2017 to the last complete month only**. It passes if the
one-sided p-value (Newey-West, 12 lags) is at most 0.05 / 3, because three ideas are judged this
way, which needs a t of about 2.4, and if the average is at least half the 1990-2016 average.
Best possible verdict: "Supported" (protocol 5.8 and 7).

## 6. Declared variants
None.

## 6b. What was seen before
All 16 members were tested on 1990-2016 and none passed alone. The mix itself was never computed
before this registration. Its 1990-2016 result will be shown as background.

## 7. Power
Nine years are available. A yearly Sharpe ratio of about 0.8 after costs is needed for an even chance
of passing.

## 8. What would falsify it
Missing the primary test, or doing no better than with families turned upside down: Not supported by
new years. Gone without its few best months, or with harsher delisting returns: Fragile. Alphas are
reported but do not decide, because several members are the known factors themselves.

## 9. Red team list
Costs of short-term reversal and seasonality; members that share the same bet under two names; one family
carrying the result.

## Notes
- The engine changes of 2026-12-22 (ties at the top, softer beta hedge) apply to H001 and H014 as members. Their recorded verdicts stay.
- The run reports only the mix after 2016. How each member did in those years is not computed for output.

## Amendments
- 2026-12-24, before the later years were opened: the coverage rule counts only stocks listed for at least 36 months, because the earnings surprise needs three years of accounts. The same goes for the other parts, each with the months its signal needs. Reason and limits are in the [protocol changelog](../docs/TESTING_PROTOCOL.md#changelog). Signal, test and bar are unchanged.

## Results (filled in after testing)
Run of 2026-12-22, commit 8f64f50, 1990-2016, later years sealed.

- Not judged. The 2017+ years stayed sealed and no result on them was computed.
- Reason: one of its parts, the earnings surprise, had only 62 complete months after 2016 (see H018). The rule asks for 72.
- Background, not evidence: in 1993-2016 the mix earned 0.34% a month before costs (t = 3.31) and 0.00% after costs (t = 0.02). In 2010-2016 it earned 0.16% after costs, t = 2.71.

Run of 2026-12-25, commit 63022c5, 2017-2025 opened once, with the coverage rule of the amendment above.

- Final exam: **-0.04% a month after costs, t = -0.39**, one-sided p = 0.648, needed 0.0167.
- Alpha: -0.09%, t = -1.50.
- Verdict: **Not supported by new years.** Mixing 16 edges that failed alone gives nothing.
