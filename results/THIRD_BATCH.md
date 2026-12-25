# Third batch: 14 new ideas, and an attack on the best edge

> [All results](README.md) · [First batch](FIRST_BATCH.md) · [Second batch](SECOND_BATCH.md)

US common stocks. Run on 25 December 2026 with commit `63022c5`. The ideas and the rules were
[committed before the run](../docs/THIRD_BATCH_PLAN.md).

For the story of each idea, with pictures, see [signals built from scratch](BUILT_FROM_SCRATCH.md).

**No new idea passed, and the best edge so far lost its place.** Net operating assets had passed every check. Under a
harder attack, much of its recent profit turned out to come from picking industries.

- [The attack on net operating assets](#the-attack-on-net-operating-assets)
- [The one that came closest](#the-one-that-came-closest)
- [All the new ideas](#all-the-new-ideas)
- [What stands out](#what-stands-out)
- [The two ideas that were waiting](#the-two-ideas-that-were-waiting)
- [Can this run be trusted?](#can-this-run-be-trusted)

## The attack on net operating assets

[Net operating assets](../hypotheses/H023-net-operating-assets.md) had already passed its final exam, so these tests could
only make it weaker. The [questions and the pass rules](../docs/STRESS_TESTS.md) were fixed before the run.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/stress-dark.svg">
  <img alt="Return per month of net operating assets in 2017–2025. As tested 0.99%, with complete debt figures 0.89% and 0.87%, inside two-digit industries 0.63%, without technology companies 0.34% and inside 12 broad industries 0.16%. At least 0.49% was needed." src="figures/stress-light.svg">
</picture>

| Question | Result | 1990–2025 | 2017–2025 |
|---|---|---:|---:|
| Is it only a bet on technology companies? | **broken** | | |
| · ranked inside 12 broad industries | | 0.50% (3.31) | 0.16% (0.57) |
| · without technology companies | | 0.46% (3.62) | 0.34% (1.34) |
| Do missing debt figures create it? | survives | | |
| · only companies that report both debt figures | | 0.72% (4.98) | 0.89% (3.59) |
| · only companies that report all four figures | | 0.83% (4.91) | 0.87% (3.44) |
| Is it gone after real costs, with 100 million dollars on each side? | survives | 0.49% (3.41) | 0.77% (3.65) |
| Does it need short selling? | survives | 0.35% (3.02) | 0.42% (1.67) |
| How much money fits in it? | about 300 million dollars on each side | 0.42% (2.91) | 0.71% (3.34) |

Return per month, with the t-statistic in brackets. The last three rows are after the
[assumed costs](../docs/STRESS_TESTS.md#the-assumed-costs): spread, commission, price impact and borrowing fee.

**So its verdict drops from "Real and tradable" to "Fragile".** What that means:
- **Over 36 years it works inside industries too.** It is the years since 2017 that fail: there, most of the return came from being on the
  right side of whole industries.
- **The answer depends on how fine the industries are.** Inside two-digit industries it still earns 0.63% (t = 2.68) in
  2017–2025. That version was reported only and does not change the verdict.
- **I expected this.** Earlier tables already implied that this question would fail, and
  [the plan said so](../docs/STRESS_TESTS.md#the-five-questions). The rule stayed as it was.
- **The costs are assumptions.** With trading costs twice as high it earns 0.25% a month over 1990–2025 (t = 1.73), which would not pass.

## The one that came closest

The [ratio machine](../hypotheses/H064-ratio-machine.md) builds 1,872 ratios from company accounts by a simple rule and learns only from the
past which ones matter. It passed every check on 1990–2016, so its locked years were opened, once.

| | 1990–2016 | 2017–2025, opened once |
|---|---:|---:|
| Return per month (t) | 0.81% (4.97) | 0.43% (1.09) |
| After costs, in stocks large enough to trade | 0.53% (3.58) | 0.29% (0.78) |

**It failed there.** The return halved, and about three quarters of it came from one year, 2024. A t of 1.09 is easy
to get by luck. With every stock counted equally it still earned 0.45% after costs (t = 3.11), but that sits in very small companies:
in stocks large enough to trade it is 0.15% (t = 0.54).

## All the new ideas

Average return per month, with the t-statistic in brackets. The main bar is t ≥ 3 both up to 2009 and up to 2016.
Most ideas start later than 1990, when their data does.

<!-- edges -->
| Edge | To 2016 | To 2009 | 2010–2016 | Alpha | After costs | Verdict |
|---|---:|---:|---:|---:|---:|---|
| [Ratio machine](../hypotheses/H064-ratio-machine.md) | 0.81% (4.97) | 0.91% (4.46) | 0.50% (2.85) | 0.56% (4.51) | 0.53% (3.58) | Faded |
| [Chart reader](../hypotheses/H060-chart-reader.md) | 0.97% (4.68) | 1.30% (5.85) | 0.02% (0.09) | 0.98% (4.42) | 0.18% (1.18) | Faded |
| [Technology peers on a fine map](../hypotheses/H046-technology-peers-fine-map.md) | 1.18% (3.14) | 1.46% (3.13) | 0.36% (0.83) | 1.36% (3.62) | −0.18% (−0.50) | Faded |
| [Technology peers](../hypotheses/H045-technology-peers.md) | 1.09% (2.83) | 1.47% (3.08) | −0.01% (−0.04) | 1.18% (2.85) | −0.07% (−0.16) | Faded |
| [Technology peers in other industries](../hypotheses/H047-technology-peers-other-industries.md) | 0.67% (2.10) | 0.92% (2.26) | −0.04% (−0.16) | 0.77% (2.16) | −0.46% (−1.29) | Too weak |
| [Technology peers over a year](../hypotheses/H048-technology-peers-slow.md) | 0.50% (1.84) | 0.50% (1.38) | 0.52% (1.93) | 0.02% (0.11) | 0.35% (1.30) | Too weak |
| [Rewritten reports](../hypotheses/H055-rewritten-reports.md) | 0.17% (0.91) | 0.32% (1.22) | −0.13% (−0.94) | 0.10% (0.72) | 0.11% (0.61) | Too weak |
| [Quiet rewriting](../hypotheses/H058-quiet-rewriting.md) | 0.07% (0.53) | 0.18% (0.99) | −0.16% (−1.03) | 0.02% (0.17) | −0.05% (−0.37) | Too weak |
| [Follow the scientists](../hypotheses/H050-follow-the-scientists.md) | 0.07% (0.35) | 0.01% (0.03) | 0.24% (1.15) | 0.45% (2.33) | 0.05% (0.27) | Too weak |
| [Rewritten in their own words](../hypotheses/H056-own-words.md) | 0.03% (0.18) | 0.12% (0.42) | −0.14% (−1.07) | −0.09% (−0.66) | −0.01% (−0.06) | Too weak |
| [Bad words slipped in](../hypotheses/H057-bad-words-slipped-in.md) | −0.05% (−0.50) | −0.04% (−0.32) | −0.06% (−0.54) | −0.19% (−2.34) | −0.10% (−1.08) | Too weak |
| [Factory heat from space](../hypotheses/H040-factory-heat.md) | −0.20% (−0.83) | −0.39% (−1.25) | 0.19% (0.65) | −0.24% (−0.80) | −0.27% (−1.26) | Too weak |
| [Factory construction from space](../hypotheses/H042-factory-construction.md) | −0.13% (−1.06) | −0.20% (−1.36) | 0.08% (0.52) | −0.18% (−1.37) | −0.21% (−1.74) | Too weak |
| [Weather in the accounts](../hypotheses/H061-weather-in-the-accounts.md) | −0.28% (−2.38) | −0.36% (−2.54) | −0.05% (−0.30) | −0.20% (−1.21) | −0.63% (−4.60) | Too weak |
<!-- /edges -->

The columns mean the same as in the [first batch](FIRST_BATCH.md#all-16-edges).

**A check without returns:** [does factory heat follow sales?](../hypotheses/H041-factory-heat-and-sales.md) One degree more
heat goes with 0.62% more sales growth in the same quarter. With t = 2.94 it just misses the bar of 3, so it counts as not shown.

## What stands out

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/hurdle3-dark.svg">
  <img alt="Bar chart of the t-statistic of 14 ideas on 1990–2016. Three clear the bar of 3: the ratio machine, the chart reader and technology peers on a fine map. None passed every check." src="figures/hurdle3-light.svg">
</picture>

- **The chart reader worked, until 2009.** A model that learned from past price charts earned 1.30% a month up to 2009 and
  0.02% in 2010–2016. It lives mostly in small stocks, where trading is expensive.
- **Following technology peers faded too.** Companies did follow the companies they share patents with. Two versions
  earned about 1.5% a month up to 2009, and little or nothing after. In stocks large enough to trade, costs take all of it.
- **Unusual data is no shortcut.** Satellite images of factories, scientists changing jobs, the weather and changes in annual reports took
  far more work than a price or an account, and none of them shows an edge.
- **Rewritten annual reports leave a trace only among small companies.** Counting every stock equally, companies that rewrite do worse by
  0.55% a month (t = 2.80). Where size counts, which is the test that decides, it is 0.17% (t = 0.91).

"Not shown" is not "shown to be zero". Some of these ideas cover few companies: factory heat has only about 50 a month.

## The two ideas that were waiting

These came from the first batch, so only 2017 onwards could judge them. In the second batch their exam
[stayed closed](SECOND_BATCH.md#the-three-ideas-from-the-first-batch) because of a rule on missing data. I
[changed that rule](../docs/TESTING_PROTOCOL.md#changelog) after seeing them stay closed, but before seeing any of their results on these years.

| Idea | Result on 2017–2025 | Verdict |
|---|---|---|
| [Post-earnings drift, every stock counted equally](../hypotheses/H018-earnings-drift-equal-weight.md) | 0.34% a month (t = 1.04, needed about 2.4) | Did not hold on new years |
| [One edge made of all 16](../hypotheses/H019-combined-edge.md) | −0.04% a month after costs (t = −0.39) | Did not hold on new years |

## Can this run be trusted?

- The seven standard factors matched the published ones again, on 1990–2016 and on 2017–2025.
- The recorded results of the first batch came out the same, except for the two whose rules had been changed on purpose.
- Net operating assets gave its recorded t-statistic of 4.02 again.
- For the three edges that were opened, the 1990–2016 results were identical before and after.
- The annual reports after mid-2021 come from a source that lacks 16% of companies. No report idea reached the final exam, so this changed nothing.

## Files
- [`scorecard_third_batch.csv`](scorecard_third_batch.csv), [`net_operating_assets_stress.csv`](net_operating_assets_stress.csv) and
  [`locked_years.csv`](locked_years.csv): the numbers on this page.
- [Registry](../hypotheses/REGISTRY.md): all 90 tests run so far. [Unseal log](../hypotheses/UNSEAL_LOG.md): what was opened.
