# Do stock-market edges survive an honest test?

[![tests](https://github.com/ptorrescol/Quantitative-market-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/ptorrescol/Quantitative-market-analysis/actions/workflows/tests.yml)

An **edge** is a simple rule that is supposed to beat the market, such as "buy cheap stocks" or "buy recent
winners". Researchers have published hundreds of them. Many look good only because someone tried
a lot of ideas and showed the best one.

**This project checks which edges are real.** We take well-known ideas, write down the test before running it,
use the same strict rules for all of them on more than 30 years of US stock prices and company
accounts, and publish every result, including the failures.

**The answer so far: of 36 ideas, one has passed every check.**

[What we found](#what-we-found) · [How we test](#how-we-test) · [Why trust it](#why-trust-it) ·
[Explore the project](#explore-the-project) · [Run it yourself](#run-it-yourself)

## What we found

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/funnel-dark.svg">
  <img alt="Edges left after each step: 33 tested on 1990–2016, 5 strong enough, 2 still there in 2010–2016, 1 after costs and stress tests, and 1 on the locked years." src="results/figures/funnel-light.svg">
</picture>

The other three ideas came from our own earlier results, so only the years from 2017 can judge them.

1. **Most famous edges are not strong enough to trust.** 26 of the 33, among them value, size and momentum, could
   be luck by our standard. That does not prove they are zero.
2. **Edges fade.** 26 of the 33 earned less in 2010–2016 than in the years before. Four that were strong at first
   had lost more than half of their return.
3. **Trading costs decide a lot.** Following industry leaders had the strongest evidence of all before costs, but
   it trades so much that costs take almost all of the gain.
4. **Calendar rules did not work on the Nasdaq.** Owning it only from Monday to Friday, only on Mondays or only
   at night did not pass, and trading costs make all three worse.
5. **One edge survived: [net operating assets](results/SECOND_BATCH.md#the-one-that-passed).** Companies with
   little money tied up in their business, for their size, beat companies with a lot. It earned 0.99% a month
   in 2017–2025, years we had kept locked, and 0.90% after costs. It still has weak points: most of
   the profit comes from technology companies, and real costs are higher than the ones we count.

### Every edge by outcome

<!-- outcomes -->
| Outcome | Edges | Which ones |
|---|---:|---|
| **Passed everything** | 1 | [Net operating assets](hypotheses/H023-net-operating-assets.md) |
| **Real on paper, lost to costs** | 1 | [Industry leaders](hypotheses/H031-industry-leaders.md) |
| **Worked once, then faded** | 4 | [Earnings-announcement premium](hypotheses/H011-announcement-premium.md), [Cash profitability](hypotheses/H024-cash-profitability.md), [Unusual trading volume](hypotheses/H029-unusual-volume.md), [Dividend month](hypotheses/H032-dividend-month.md) |
| **Evidence too weak** | 26 | [Low beta](hypotheses/H001-low-beta.md), [Size](hypotheses/H002-size.md), [Value](hypotheses/H003-value.md), [Momentum 12-1](hypotheses/H004-momentum.md), [Short-term reversal](hypotheses/H005-short-term-reversal.md), [Gross profitability](hypotheses/H006-gross-profitability.md), [Asset growth](hypotheses/H007-asset-growth.md), [Accruals](hypotheses/H008-accruals.md), [Net share issuance](hypotheses/H009-net-share-issuance.md), [Post-earnings drift](hypotheses/H010-earnings-drift.md), [Idiosyncratic volatility](hypotheses/H012-idiosyncratic-volatility.md), [Lottery stocks (MAX)](hypotheses/H013-max-lottery.md), [52-week high](hypotheses/H014-52-week-high.md), [Industry momentum](hypotheses/H015-industry-momentum.md), [Return seasonality](hypotheses/H016-return-seasonality.md), [Nasdaq: Monday's open to Friday's close](hypotheses/H020-nasdaq-week-without-weekend.md), [Nasdaq: Monday's open to Monday's close](hypotheses/H021-nasdaq-monday.md), [Nasdaq: hold it only at night](hypotheses/H022-nasdaq-night.md), [Research spending](hypotheses/H025-research-spending.md), [Improving companies (F-score)](hypotheses/H026-improving-companies.md), [Risk of failure](hypotheses/H027-failure-risk.md), [Hard-to-trade stocks](hypotheses/H028-illiquidity.md), [Long-term reversal](hypotheses/H030-long-term-reversal.md), [Stock splits](hypotheses/H033-stock-splits.md), [New listings](hypotheses/H034-new-listings.md), [Turn of the month](hypotheses/H035-turn-of-the-month.md) |
| **Did not hold on new years** | 1 | [Net share issuance, every stock counted equally](hypotheses/H017-net-share-issuance-equal-weight.md) |
| **Too little data to say** | 1 | [S&P 500 changes](hypotheses/H036-sp500-changes.md) |
| **Waiting for the final exam** | 2 | [Post-earnings drift, every stock counted equally](hypotheses/H018-earnings-drift-equal-weight.md), [One edge made of all 16](hypotheses/H019-combined-edge.md) |
<!-- /outcomes -->

Click an edge to see what we predicted, how we tested it and what came out. The full numbers are in the results of the
[first 16 edges](results/FIRST_BATCH.md) and the [next 20](results/SECOND_BATCH.md).

## How we test

```mermaid
flowchart LR
    A["Write down<br>the prediction"] --> B["1990–2009<br>is it strong?"]
    B --> C["2010–2016<br>does it last?"]
    C --> D["Try to<br>break it"]
    D --> E["2017 onwards<br>one final exam"]
    E --> F["Verdict"]
```

For most edges we buy the tenth of stocks the idea likes best, sell the tenth it likes least, repeat every
month, and measure the difference.

1. **Predict first.** Each edge gets a file with the expected result and the exact test, saved before the
   test runs. Nobody can move the goalposts afterwards.
2. **Set a high bar.** The result needs a t-statistic of at least 3. The *t-statistic* says how hard a result is to
   explain by luck. The usual bar is 2, but testing many ideas always produces a few lucky winners.
3. **Check that it lasts.** It must keep at least half of its return in 2010–2016.
4. **Try to break it.** We take away trading costs, the best months, the largest companies and whole industries, trade
   a month late, and check that known effects do not already explain it.
5. **One final exam.** The code keeps the years from 2017 locked. An edge that passes everything else gets
   one try on them, and [every opening is recorded](hypotheses/UNSEAL_LOG.md).

The exact rules are in the [testing protocol](docs/TESTING_PROTOCOL.md).

## Why trust it

- **It reproduces published results.** Seven standard factors, rebuilt from raw data, match the ones
  Kenneth French publishes, with correlations from 0.956 to above 0.999.
- **It is tested on fake markets** where we know the right answer. It finds the edges we plant, and its false alarms are
  as rare as they should be.
- **It does not peek.** Company accounts are used only after they were public.
- **Every test counts.** All tests, including secondary versions, are in a [public list](hypotheses/REGISTRY.md),
  and the more we run, the harder it gets to pass.
- **Changes are on record.** When we change a rule, the date and reason go in the
  [changelog](docs/TESTING_PROTOCOL.md#changelog), including changes made after seeing a result.

**What it cannot tell you:** the costs leave out commissions, the effect of large orders on prices and the
fee for borrowing stocks, and an edge that worked until 2025 can still stop working.

## Explore the project

| If you want | Go to |
|---|---|
| all the numbers and charts | [first 16 edges](results/FIRST_BATCH.md), [next 20 ideas](results/SECOND_BATCH.md) |
| one edge in detail | [`hypotheses/`](hypotheses/README.md), one file per edge |
| the rules | [testing protocol](docs/TESTING_PROTOCOL.md) |
| the plan and what comes next | [research plan](docs/RESEARCH_PLAN.md), [next batch](docs/THIRD_BATCH.md) |
| the code | [`src/edgetest/`](src/edgetest/README.md), with its [settings](configs/) and [tests](tests/) |

## Run it yourself

The tests of the code use simulated data, so anyone can run them:

```
pip install -e ".[dev]"
pytest
```

Testing the edges needs your own licence for the data. See the [engine guide](src/edgetest/README.md).

## Data and licence

Prices come from CRSP and company accounts from Compustat, both through WRDS. They are licensed, so this
repository holds only code, methods and summary results, with no raw or company-level data.

This is a research project, not investment advice. The code is under the [MIT licence](LICENSE).
