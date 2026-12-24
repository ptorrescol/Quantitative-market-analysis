# First batch: 16 famous edges

> [All results](README.md) · [Second batch](SECOND_BATCH.md)

US common stocks, January 1990 to December 2016. Run on 22 December 2026 with commit
`289264c`. Data from 2017 onwards stayed sealed for all 16.

**No edge passed.** Fifteen were too weak and one has faded.

- [All 16 edges](#all-16-edges)
- [What stands out](#what-stands-out)
- [Before and after 2009](#before-and-after-2009)
- [Leads, not results](#leads-not-results)
- [Is the engine right?](#is-the-engine-right)
- [Problems I found in my own tests](#problems-i-found-in-my-own-tests)

## All 16 edges

Average return per month from buying the stocks predicted to do well and selling those
predicted to do badly, with the t-statistic in brackets. The main bar is t ≥ 3 in both 1990–2009 and 1990–2016.

<!-- edges -->
| Edge | 1990–2016 | 1990–2009 | 2010–2016 | Alpha | After costs | Verdict |
|---|---:|---:|---:|---:|---:|---|
| [Earnings-announcement premium](../hypotheses/H011-announcement-premium.md) | 0.41% (2.92) | 0.57% (3.30) | −0.03% (−0.18) | 0.34% (2.90) | −0.24% (−1.58) | Faded |
| [Accruals](../hypotheses/H008-accruals.md) | 0.74% (2.72) | 0.89% (2.51) | 0.33% (1.25) | 0.94% (3.80) | 0.54% (2.32) | Too weak |
| [Low beta](../hypotheses/H001-low-beta.md) | 1.01% (2.09) | 0.47% (0.80) | 2.56% (5.61) | −0.31% (−0.89) | 0.76% (1.66) | Too weak |
| [Post-earnings drift](../hypotheses/H010-earnings-drift.md) | 0.44% (2.07) | 0.51% (1.87) | 0.22% (1.30) | 0.20% (1.23) | 0.29% (1.36) | Too weak |
| [Return seasonality](../hypotheses/H016-return-seasonality.md) | 0.52% (2.05) | 0.84% (2.83) | −0.41% (−1.59) | 0.58% (1.90) | −0.18% (−0.80) | Too weak |
| [Gross profitability](../hypotheses/H006-gross-profitability.md) | 0.47% (1.85) | 0.60% (2.02) | 0.10% (0.21) | 0.46% (3.40) | 0.34% (1.30) | Too weak |
| [Momentum 12-1](../hypotheses/H004-momentum.md) | 0.83% (1.69) | 0.90% (1.42) | 0.62% (1.18) | 1.04% (1.88) | 0.52% (1.32) | Too weak |
| [Net share issuance](../hypotheses/H009-net-share-issuance.md) | 0.34% (1.56) | 0.44% (1.58) | 0.07% (0.27) | 0.20% (1.40) | 0.25% (1.16) | Too weak |
| [Idiosyncratic volatility](../hypotheses/H012-idiosyncratic-volatility.md) | 0.47% (1.03) | 0.54% (0.90) | 0.28% (0.68) | 0.05% (0.22) | −0.36% (−0.87) | Too weak |
| [Asset growth](../hypotheses/H007-asset-growth.md) | 0.15% (0.67) | 0.23% (0.86) | −0.09% (−0.29) | 0.07% (0.50) | 0.05% (0.22) | Too weak |
| [Lottery stocks (MAX)](../hypotheses/H013-max-lottery.md) | 0.29% (0.66) | 0.30% (0.51) | 0.27% (0.83) | 0.03% (0.15) | −0.40% (−0.86) | Too weak |
| [Size](../hypotheses/H002-size.md) | 0.14% (0.47) | 0.20% (0.53) | −0.04% (−0.11) | 0.41% (1.59) | 0.06% (0.27) | Too weak |
| [Industry momentum](../hypotheses/H015-industry-momentum.md) | 0.05% (0.22) | 0.08% (0.30) | −0.05% (−0.15) | −0.41% (−1.70) | −0.28% (−1.31) | Too weak |
| [52-week high](../hypotheses/H014-52-week-high.md) | 0.06% (0.10) | 0.04% (0.06) | 0.10% (0.15) | −0.34% (−0.94) | −0.49% (−1.09) | Too weak |
| [Value](../hypotheses/H003-value.md) | −0.01% (−0.02) | −0.05% (−0.10) | 0.12% (0.19) | −0.03% (−0.09) | −0.21% (−0.58) | Too weak |
| [Short-term reversal](../hypotheses/H005-short-term-reversal.md) | −0.16% (−0.62) | −0.25% (−0.80) | 0.12% (0.40) | −0.12% (−0.41) | −0.96% (−3.02) | Too weak |
<!-- /edges -->

- **t** measures how sure one can be that the return is not luck. Higher is surer.
- **Alpha** is what is left after removing the return explained by six known factors
  (market, size, value, profitability, investment and momentum).
- **After costs** uses only stocks large enough to trade and subtracts half the bid–ask
  spread on each trade. It leaves out commissions, price impact and the fee for
  borrowing stocks, so real costs are higher.
- **Verdict:** "Too weak" is the level called *False* in the
  [protocol](../docs/TESTING_PROTOCOL.md#7-verdict-scale): the main test was missed. An edge
  can be real and still miss it. "Faded", called *Decayed* there, means strong at first and gone later.

## What stands out

**Accruals came closest.** Companies whose profits come from accounting items instead of
cash earned less. Known factors do not explain it (alpha t = 3.80) and it is the only
edge still significant after costs (t = 2.32). It missed the main bar (t = 2.72) and kept
only about a third of its return after 2009.

**The earnings-announcement premium has faded.** It is the only edge that cleared the bar
in 1990–2009 (t = 3.30). It then earned about zero, and it loses money after costs.

**Low beta looks better than it is.** Its 2.56% a month in 2010–2016 is partly the market
going up, because my hedge did not remove all the market exposure. Once known factors are
removed, the alpha is negative.

**Value earned nothing.** I refresh the ranking every month with new prices, unlike the
published factor, which is formed once a year. My rebuilt version of the published factor
does match it (see below).

## Before and after 2009

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/decay-dark.svg">
  <img alt="Average monthly return of each edge in 1990–2009 and in 2010–2016. Twelve of sixteen earned less in the later period; low beta is the large exception." src="figures/decay-light.svg">
</picture>

Twelve of the 16 edges earned less in 2010–2016. The exceptions are low beta, value,
short-term reversal and the 52-week high, and the last three stayed close to zero.

## Leads, not results

The main test gives large companies more weight. When every stock counts equally, so that
small companies dominate, five edges are much stronger:

| Edge | Return per month | t |
|---|---:|---:|
| Post-earnings drift | 1.19% | 5.62 |
| Return seasonality | 0.53% | 4.05 |
| Net share issuance | 1.06% | 3.73 |
| Asset growth | 1.00% | 3.33 |
| Accruals | 0.83% | 3.26 |

These versions were declared in advance as secondary tests, and they do not change any
verdict. Trading costs remove most of the return: only net share issuance (0.41% a month)
and asset growth (0.19%) keep a clear part of it. Any follow-up needs years that were not
used to find it.

## Is the engine right?

Before testing any edge, I rebuilt seven standard factors and compared them with the ones
[Kenneth French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html)
publishes. Average return per month, 1990–2016:

<!-- factors -->
| Factor | Correlation | Ours | Published | Gap | Result |
|---|---:|---:|---:|---:|---|
| Market | 1.000 | 0.86% | 0.86% | −0.001% | pass |
| Size | 0.998 | 0.16% | 0.19% | −0.026% | pass |
| Value | 0.997 | 0.28% | 0.27% | +0.011% | pass |
| Profitability | 0.956 | 0.27% | 0.36% | −0.086% | pass |
| Investment | 0.992 | 0.26% | 0.25% | +0.010% | pass |
| Momentum | 1.000 | 0.52% | 0.52% | +0.002% | pass |
| Short-term reversal | 0.999 | 0.21% | 0.21% | −0.003% | pass |
<!-- /factors -->

Profitability is the weakest match, so edges built on it (gross profitability, accruals and
post-earnings drift) deserve a little more caution.

**One rule changed after I saw this check.** In the first run, market and size missed a limit
on the average gap, even though their correlations were 0.99998 and 0.998. The limit became
stricter the closer the match, so it rejected gaps too small to matter. I changed it before
any edge was tested. The [changelog](../docs/TESTING_PROTOCOL.md#changelog) has the details.

## Problems I found in my own tests

None of these changes a verdict. All three were fixed before the second batch.

1. **"Not a few firms" was too harsh.** It removed each edge's biggest winners after the
   fact, and all 16 edges failed it. On simulated data it also failed a real edge.
2. **The 52-week high had an empty top group in 34 of 324 months,** because too many stocks
   were tied at their high. With five groups instead of ten no month is missing, and the
   result is still nothing (t = 0.44).
3. **The low-beta hedge left market exposure in.** Low beta has not been
   judged again with the corrected hedge.

## Files

- [`scorecard.csv`](scorecard.csv): the numbers in the main table.
- [`factor_check.csv`](factor_check.csv): the comparison with the published factors.
- [Registry](../hypotheses/REGISTRY.md): every test run, including secondary versions.
- `python scripts/make_figures.py` redraws the charts and tables from these files.
