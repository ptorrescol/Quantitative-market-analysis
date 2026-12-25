# Do stock-market edges survive an honest test?

**By Pablo Torres**

[![tests](https://github.com/ptorrescol/Quantitative-market-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/ptorrescol/Quantitative-market-analysis/actions/workflows/tests.yml)
![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-257de0)
[![MIT licence](https://img.shields.io/badge/licence-MIT-257de0)](LICENSE)

An **edge** is a simple rule that is supposed to beat the market, such as "buy cheap stocks" or "buy recent
winners". Researchers have published hundreds of them. Many look good only because someone tried
a lot of ideas and showed the best one.

I built a testing engine that gives every idea the same strict exam on US stocks since 1990. The rules are
written down before each test, and every verdict is published, including the failures.

**So far I have tested 36 ideas. One passed every check.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/overview-dark.svg">
  <img alt="Dot plot of the t-statistics of 33 edges on 1990–2016. 28 are below the bar of 3. Five are above it, and only net operating assets, at 4.02, passed every later check." src="results/figures/overview-light.svg">
</picture>

<sub>The other three ideas came from my own earlier results, so only the years from 2017 can judge them.</sub>

[What I found](#what-i-found) · [How it works](#how-it-works) · [Why trust it](#why-trust-it) ·
[What I built](#what-i-built) · [Explore](#explore-the-project) · [Run it](#run-it-yourself)

## What I found

1. **Most famous edges are not strong enough to trust.** 28 of the 33, among them value, size and momentum, missed
   the bar. That does not prove they are zero.
2. **Edges fade.** 26 of the 33 earned less in 2010–2016 than in the years before. Four that were strong at first
   had lost more than half of their return.
3. **Trading costs decide a lot.** Following industry leaders had the strongest evidence of all before costs, but
   it replaces about 80% of its stocks every month, and costs turn its gain into a loss.
4. **Calendar rules did not work on the Nasdaq.** Owning it only from Monday to Friday, only on Mondays or only
   at night did not pass, and trading costs make all three worse.
5. **One edge survived: [net operating assets](results/SECOND_BATCH.md#the-one-that-passed).** This is what a company
   uses to run its business, such as stock, factories and unpaid bills from customers, minus what it owes in daily
   business. Companies with a low figure for their size beat companies with a high one.

| Net operating assets | Return per month | t-statistic |
|---|---:|---:|
| 1990–2016, used to test it | 0.73% | 4.02 |
| 2010–2016 only, to see if it lasts | 0.42% | 1.74 |
| **2017–2025, locked until the end** | **0.99%** | **4.23** |
| 2017–2025 after trading costs, larger stocks only | 0.90% | 4.29 |

It is not a new discovery: it was published in 2004. It also has weak points:

- It only just passed the check that it lasts. In 2010–2016 it kept 50.3% of its earlier return, and the rule asks for 50%.
- Most of the profit comes from technology companies, and it is much weaker lately when small companies count as much
  as large ones.
- I predicted two things about why it works, and only one held. So the reason behind it is still open.
- Real costs are higher than the ones I count.

<details>
<summary><b>See all 36 edges by outcome</b></summary>

<!-- outcomes -->
| Outcome | Edges | Which ones |
|---|---:|---|
| **Passed every check** | 1 | [Net operating assets](hypotheses/H023-net-operating-assets.md) |
| **Lost to costs** | 1 | [Industry leaders](hypotheses/H031-industry-leaders.md) |
| **Faded** | 4 | [Earnings-announcement premium](hypotheses/H011-announcement-premium.md), [Cash profitability](hypotheses/H024-cash-profitability.md), [Unusual trading volume](hypotheses/H029-unusual-volume.md), [Dividend month](hypotheses/H032-dividend-month.md) |
| **Too weak** | 26 | [Low beta](hypotheses/H001-low-beta.md), [Size](hypotheses/H002-size.md), [Value](hypotheses/H003-value.md), [Momentum 12-1](hypotheses/H004-momentum.md), [Short-term reversal](hypotheses/H005-short-term-reversal.md), [Gross profitability](hypotheses/H006-gross-profitability.md), [Asset growth](hypotheses/H007-asset-growth.md), [Accruals](hypotheses/H008-accruals.md), [Net share issuance](hypotheses/H009-net-share-issuance.md), [Post-earnings drift](hypotheses/H010-earnings-drift.md), [Idiosyncratic volatility](hypotheses/H012-idiosyncratic-volatility.md), [Lottery stocks (MAX)](hypotheses/H013-max-lottery.md), [52-week high](hypotheses/H014-52-week-high.md), [Industry momentum](hypotheses/H015-industry-momentum.md), [Return seasonality](hypotheses/H016-return-seasonality.md), [Nasdaq: Monday's open to Friday's close](hypotheses/H020-nasdaq-week-without-weekend.md), [Nasdaq: Monday's open to Monday's close](hypotheses/H021-nasdaq-monday.md), [Nasdaq: hold it only at night](hypotheses/H022-nasdaq-night.md), [Research spending](hypotheses/H025-research-spending.md), [Improving companies (F-score)](hypotheses/H026-improving-companies.md), [Risk of failure](hypotheses/H027-failure-risk.md), [Hard-to-trade stocks](hypotheses/H028-illiquidity.md), [Long-term reversal](hypotheses/H030-long-term-reversal.md), [Stock splits](hypotheses/H033-stock-splits.md), [New listings](hypotheses/H034-new-listings.md), [Turn of the month](hypotheses/H035-turn-of-the-month.md) |
| **Did not hold on new years** | 1 | [Net share issuance, every stock counted equally](hypotheses/H017-net-share-issuance-equal-weight.md) |
| **Too little data** | 1 | [S&P 500 changes](hypotheses/H036-sp500-changes.md) |
| **Waiting for its exam** | 2 | [Post-earnings drift, every stock counted equally](hypotheses/H018-earnings-drift-equal-weight.md), [One edge made of all 16](hypotheses/H019-combined-edge.md) |
<!-- /outcomes -->

</details>

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/periods-dark.svg">
  <img alt="Timeline of the three sets of years: 1990–2009 asks if an edge is strong, 2010–2016 if it lasts, and 2017–2025 stays locked for one final exam." src="results/figures/periods-light.svg">
</picture>

For most edges, the test buys the tenth of stocks the idea likes best, sells the tenth it likes least, repeats
every month, and measures the difference.

1. **Predict first.** Each edge gets a file with the expected result and the exact test, saved before the
   test runs, so the goalposts cannot move.
2. **Set a high bar.** The result needs a t-statistic of at least 3. The *t-statistic* says how hard a result is to
   explain by luck. The usual bar is 2, but testing many ideas always produces a few lucky winners.
3. **Check that it lasts.** It must keep at least half of its return in 2010–2016.
4. **Try to break it.** Take away trading costs, the best months, the largest companies and whole industries, trade
   a month late, and check that known effects do not already explain it.
5. **Give one final exam.** The code keeps the years from 2017 locked. An edge that passes everything else gets
   one try on them, and [every opening is recorded](hypotheses/UNSEAL_LOG.md).
   For the calendar ideas and the S&P 500 changes I had already seen some averages from those years, so they would also
   have to hold on data from 2026.

The exact rules are in the [testing protocol](docs/TESTING_PROTOCOL.md).

## Why trust it

- **It reproduces published results.** Seven standard factors, rebuilt from raw data, match the ones
  Kenneth French publishes, with correlations from 0.956 to above 0.999.
- **It is tested on fake markets** where the right answer is known. It finds the edges planted there, and its false
  alarms are as rare as they should be.
- **It does not peek.** Company accounts are used only after they were public.
- **Every test counts.** All main tests and the secondary versions announced in advance are in a [public list](hypotheses/REGISTRY.md),
  and the more there are, the harder it gets to pass.
- **Changes are on record.** When a rule changes, the date and reason go in the
  [changelog](docs/TESTING_PROTOCOL.md#changelog), including changes made after seeing a result.

**What it cannot tell you:** the locked years were locked in my code, but other researchers had already published on
some of them. The costs leave out commissions, the effect of large orders on prices and the
fee for borrowing stocks. And an edge that worked until 2025 can still stop working.

## What I built

`edgetest`, a Python engine that takes an idea from raw prices to a verdict:

```mermaid
flowchart LR
    A["Prices and<br>company accounts"] --> B["Monthly table of<br>what was known<br>at the time"]
    B --> C["Rank stocks,<br>build portfolios"]
    C --> D["Statistics and<br>stress tests"]
    D --> E["Verdict"]
    F["Simulated markets"] -. check .-> B
    G["Published factors"] -. check .-> C
```

| Area | What is in it |
|---|---|
| **Statistics** | Newey–West errors, Fama–MacBeth regressions, block bootstrap, shuffled-signal tests, corrections for many tests (Holm, Benjamini–Yekutieli), deflated Sharpe ratio |
| **Finance** | long–short portfolios on NYSE breakpoints, factor models, delisted companies, trading costs by year and size |
| **Data** | DuckDB and pandas on daily prices and quarterly accounts, with dates of publication respected |
| **Software** | a test suite on simulated data that runs on every push, settings kept apart from code, one command for a whole batch |

## Explore the project

| If you want | Go to |
|---|---|
| all the numbers and charts | [results](results/README.md) |
| one edge in detail | [`hypotheses/`](hypotheses/README.md), one file per edge |
| the rules | [testing protocol](docs/TESTING_PROTOCOL.md) |
| the plan and what comes next | [research plan](docs/RESEARCH_PLAN.md), [next batch](docs/THIRD_BATCH.md) |
| the code | [`src/edgetest/`](src/edgetest/README.md), with its [settings](configs/) and [tests](tests/) |

## Run it yourself

No licensed data is needed for this. The demo puts one planted edge and one useless one through the full exam on a
simulated market, in under a minute. The tests take about five.

```
git clone https://github.com/ptorrescol/Quantitative-market-analysis.git
cd Quantitative-market-analysis
python -m venv .venv && source .venv/bin/activate     # on Windows: .venv\Scripts\activate
pip install -e ".[dev]"
python scripts/demo.py
pytest
```

Testing the edges needs your own licence for the data. See the [engine guide](src/edgetest/README.md).

## Data and licence

Prices come from CRSP and company accounts from Compustat, both through WRDS. They are licensed, so this
repository holds only code, methods and summary results, with no raw or company-level data.

This is a research project, not investment advice. The code is under the [MIT licence](LICENSE).
