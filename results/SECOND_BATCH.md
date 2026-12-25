# Second batch: 20 ideas

> [All results](README.md) · [First batch](FIRST_BATCH.md) · [Third batch](THIRD_BATCH.md)
>
> **Update of 25 December 2026.** Net operating assets [failed a harder test](THIRD_BATCH.md#the-attack-on-net-operating-assets)
> and is now "Fragile". The two ideas that could not be judged here [did not hold on the new years](THIRD_BATCH.md#the-two-ideas-that-were-waiting).
> The text below describes the run of 22 December. The verdicts in the tables are the current ones.

US common stocks. Run on 22 December 2026 with commit `8f64f50`. The rules for each idea and for
opening the years from 2017 were [committed before the run](../docs/SECOND_BATCH_PLAN.md).

**One idea passed everything in this run: net operating assets.** Of the others, 16 did not pass, one had too
little data, and two could not be judged yet.

- [The one that passed](#the-one-that-passed)
- [The ideas tested on 1990–2016](#the-ideas-tested-on-19902016)
- [What stands out](#what-stands-out)
- [The three ideas from the first batch](#the-three-ideas-from-the-first-batch)
- [Can this run be trusted?](#can-this-run-be-trusted)

## The one that passed

[Net operating assets](../hypotheses/H023-net-operating-assets.md) compares what a company has tied up
in its business with its size. Companies with little tied up beat those with a lot. I buy the lowest
tenth and sell the highest tenth, giving larger companies more weight.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/noa-dark.svg">
  <img alt="Average monthly return of net operating assets: 0.84% in 1990–2009, 0.42% in 2010–2016 and 0.99% in the locked years 2017–2025." src="figures/noa-light.svg">
</picture>

| | 2017–2025, opened once | 1990–2025 |
|---|---:|---:|
| Return per month (t) | 0.99% (4.23) | 0.79% (5.32) |
| After costs, in stocks large enough to trade | 0.90% (4.29) | 0.68% (4.68) |
| Left after six known factors | not run on its own | 0.81% (5.36) |

It also beat all 1,000 shuffled versions of the signal, still works when traded one month late, and
survives the strictest correction for 59 tests (57 run so far and the two still waiting).

**Reasons to stay careful:**
- **It only just passed the check that it lasts.** In 2010–2016 it earned 0.42% a month (t = 1.74), which is 50.3% of
  its earlier return. The rule asks for 50%.
- **It leans on technology companies.** They produced most of the profit. Without them it still
  earns 0.46% a month (t = 3.62) over 1990–2025.
- **It is weaker in small companies lately.** Counting every stock equally, 2017–2025 gives 0.54%
  (t = 1.60), and 0.18% (t = 0.61) with five groups instead of ten.
- **The reason behind it is still open.** I made two predictions about why it works. One held: it is not asset growth
  under another name. The other did not: most of the gain was to come from the stocks sold, but slightly more came from
  the ones bought. The protocol calls such an edge "unexplained".
- **Real costs are higher.** Commissions, price impact and the fee for borrowing stocks are not included here ([tested later](THIRD_BATCH.md#the-attack-on-net-operating-assets)).
- **One choice was not tested.** When a debt item is missing in the accounts, I count it as zero ([tested later](THIRD_BATCH.md#the-attack-on-net-operating-assets)).
- **It is not a new discovery.** It was published in 2004. What is new here is that it held on years
  I had locked away.

## The ideas tested on 1990–2016

Average return per month, with the t-statistic in brackets. The main bar is t ≥ 3 both up to 2009
and up to 2016. The Nasdaq ideas start in 1992, when my opening prices do.

<!-- edges -->
| Edge | To 2016 | To 2009 | 2010–2016 | Alpha | After costs | Verdict |
|---|---:|---:|---:|---:|---:|---|
| [Industry leaders](../hypotheses/H031-industry-leaders.md) | 1.07% (5.00) | 1.17% (4.24) | 0.80% (3.93) | 0.85% (2.55) | 0.18% (0.25) | Lost to costs |
| [Dividend month](../hypotheses/H032-dividend-month.md) | 0.29% (4.88) | 0.38% (5.64) | 0.04% (0.49) | 0.28% (4.87) | −0.28% (−2.79) | Faded |
| [Net operating assets](../hypotheses/H023-net-operating-assets.md) | 0.73% (4.02) | 0.84% (3.72) | 0.42% (1.74) | 0.70% (3.62) | 0.61% (3.40) | Broken by a later test |
| [Unusual trading volume](../hypotheses/H029-unusual-volume.md) | 0.47% (3.32) | 0.66% (4.28) | −0.08% (−0.33) | 0.49% (3.29) | −0.58% (−2.95) | Faded |
| [Cash profitability](../hypotheses/H024-cash-profitability.md) | 0.77% (3.02) | 0.92% (3.05) | 0.35% (0.83) | 0.64% (4.03) | 0.58% (2.56) | Faded |
| [Research spending](../hypotheses/H025-research-spending.md) | 0.83% (2.34) | 0.93% (2.07) | 0.54% (1.20) | 0.93% (3.12) | 0.50% (1.62) | Too weak |
| [Turn of the month](../hypotheses/H035-turn-of-the-month.md) | 0.064% a day (2.05) | 0.079% a day (2.09) | 0.020% a day (0.39) | 0.18% (1.70) | −0.77% (−3.12) | Too weak |
| [S&P 500 changes](../hypotheses/H036-sp500-changes.md) | 1.09% (1.82) | 1.80% (2.59) | −0.47% (−0.58) | 0.91% (1.87) | 0.19% (0.36) | Too little data |
| [Nasdaq: hold it only at night](../hypotheses/H022-nasdaq-night.md) | 1.04% (1.71) | 1.24% (1.48) | 0.54% (1.80) | 0.62% (2.03) | −14.76% (−4.14) | Too weak |
| [Risk of failure](../hypotheses/H027-failure-risk.md) | 0.75% (1.53) | 0.98% (1.66) | 0.10% (0.13) | 0.38% (1.63) | 0.12% (0.32) | Too weak |
| [Improving companies (F-score)](../hypotheses/H026-improving-companies.md) | 0.61% (1.20) | 0.57% (0.86) | 0.73% (1.56) | 0.12% (0.35) | −0.07% (−0.11) | Too weak |
| [Hard-to-trade stocks](../hypotheses/H028-illiquidity.md) | 0.31% (1.19) | 0.39% (1.15) | 0.10% (0.36) | 0.18% (2.07) | 0.24% (1.16) | Too weak |
| [Long-term reversal](../hypotheses/H030-long-term-reversal.md) | 0.38% (1.19) | 0.48% (1.41) | 0.10% (0.14) | 0.01% (0.03) | 0.12% (0.44) | Too weak |
| [Stock splits](../hypotheses/H033-stock-splits.md) | 0.10% (0.54) | 0.10% (0.45) | 0.10% (0.32) | 0.24% (1.60) | 0.05% (0.25) | Too weak |
| [New listings](../hypotheses/H034-new-listings.md) | 0.06% (0.26) | 0.07% (0.25) | 0.02% (0.10) | −0.17% (−1.66) | −0.04% (−0.19) | Too weak |
| [Nasdaq: Monday's open to Friday's close](../hypotheses/H020-nasdaq-week-without-weekend.md) | −0.07% (−0.55) | −0.03% (−0.16) | −0.18% (−0.98) | −0.02% (−0.22) | −3.11% (−4.30) | Too weak |
| [Nasdaq: Monday's open to Monday's close](../hypotheses/H021-nasdaq-monday.md) | −0.047% a day (−1.37) | −0.067% a day (−1.49) | 0.003% a day (0.09) | −0.50% (−3.46) | −2.96% (−4.41) | Too weak |
<!-- /edges -->

The columns mean the same as in the [first batch](FIRST_BATCH.md#all-16-edges). The protocol calls
"Lost to costs" and "Broken by a later test" both *Fragile*. Industry leaders got that level because it missed the deflated Sharpe ratio, a check that allows for
the number of ideas tried (0.918, needs 0.95). It also failed after costs.

## What stands out

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/hurdle2-dark.svg">
  <img alt="Bar chart of the t-statistic of 17 ideas on 1990–2016. Five clear the bar of 3, and only net operating assets passed every other check, until a later test broke it." src="figures/hurdle2-light.svg">
</picture>

**Five ideas cleared the main bar, and four of them failed afterwards.** Cash profitability, unusual
trading volume and the dividend month faded after 2009. Industry leaders did not fade, but the
strategy replaces about 80% of its stocks every month. Over all stocks, costs turn a gain of 1.07% a month into a loss
of 3.27%. In stocks large enough to trade it earned 0.80% before costs, not surely enough (t = 1.08), and 0.18% after.

**The Nasdaq ideas did not work.**
- *Monday's open to Friday's close:* skipping the weekend earned slightly less than always holding (t = −0.55).
- *Monday's open to Monday's close:* Mondays were no better than other days (t = −1.37).
- *Only at night:* nights did beat days, by 1.04% a month, but not surely enough (t = 1.71), and
  trading twice a day costs far more than that.
- Repeating the three tests on QQQ, the fund, leads to the same verdicts.

**S&P 500 changes could not be tested properly.** Only eight stocks were on the smaller side in a
typical month. That is no evidence either way.

## The three ideas from the first batch

These came from what I saw in 1990–2016, so only 2017 onwards could judge them.

| Idea | Result on 2017–2025 | Verdict |
|---|---|---|
| [Net share issuance, every stock counted equally](../hypotheses/H017-net-share-issuance-equal-weight.md) | 1.27% a month (t = 1.62, needed about 2.4) | Did not hold on new years |
| [Post-earnings drift, every stock counted equally](../hypotheses/H018-earnings-drift-equal-weight.md) | not opened in this run | [Did not hold on new years](THIRD_BATCH.md#the-two-ideas-that-were-waiting) |
| [One edge made of all 16](../hypotheses/H019-combined-edge.md) | not opened in this run | [Did not hold on new years](THIRD_BATCH.md#the-two-ideas-that-were-waiting) |

**Net share issuance** earned as much as before, but with swings too large to rule out luck: about
−48% in 2020 and +57% in 2022. In stocks large enough to trade it earned 0.31% after costs (t = 0.57).

**The other two stayed locked because of my own data rule.** It asks for 72 months in which enough
stocks have the signal, and the earnings surprise has 62. The probable cause, not confirmed yet, is that it needs
three years of accounts and many companies listed in 2020 and 2021 did not have them. No result on those
years was computed, so both could still get a clean exam.

**Mixing the 16 edges did not help on the old years.** The mix earned 0.34% a month before costs in 1993–2016
(t = 3.31) and 0.00% after costs. This is background only and decides nothing.

## Can this run be trusted?

- The seven standard factors matched the published ones again, on 1990–2016 and on 2017–2025. The weakest is
  profitability, with a correlation of 0.945 on the later years.
- The recorded results of the first batch came out the same. Low beta and the 52-week high were left out of this
  check because their rules had been [changed on purpose](../docs/TESTING_PROTOCOL.md#changelog).
- For both edges that were opened, the 1990–2016 results were the same before and after, within the limit of 0.01% a month.
  For net operating assets, 2010–2016 gives 0.421% in the first part of the run and 0.420% in the second.
- The main numbers of net operating assets were recomputed separately from its monthly returns and agree.

## Files
- [`scorecard_second_batch.csv`](scorecard_second_batch.csv), [`net_operating_assets.csv`](net_operating_assets.csv)
  and [`factor_check_2017_onwards.csv`](factor_check_2017_onwards.csv): the numbers on this page.
- [Registry](../hypotheses/REGISTRY.md): every test run so far. [Unseal log](../hypotheses/UNSEAL_LOG.md): what was opened.
