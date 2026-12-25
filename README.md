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

**So far I have tested 50 ideas, and none stands today.** Two of them passed every check on 1990–2016 and looked like real
finds. One failed on years I had kept locked, and the other broke when I attacked it harder.

| Ideas tested | Tests on record | Years of US stocks | Still standing |
|:---:|:---:|:---:|:---:|
| **50** | **[90](hypotheses/REGISTRY.md)** | **36** (1990–2025) | **0** |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/overview-dark.svg">
  <img alt="Dot plot of the t-statistics of 47 edges on 1990–2016. 39 are below the bar of 3 and eight are above it. Only two of those, net operating assets and the ratio machine, reached the locked years, and both failed in the end." src="results/figures/overview-light.svg">
</picture>

<sub>The other three ideas came from my own earlier results, so only the years from 2017 can judge them.</sub>

[Built from scratch](#signals-i-built-from-scratch) · [What I found](#what-i-found) · [How it works](#how-it-works) · [Why trust it](#why-trust-it) ·
[What I built](#what-i-built) · [Explore](#explore-the-project) · [Run it](#run-it-yourself)

## Signals I built from scratch

The most original part of the project. Prices and company accounts are what everybody uses, so I made signals of my own from satellite images,
patents, scientific papers and text. **[See how each one works](results/BUILT_FROM_SCRATCH.md)**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/heat-from-space-dark.svg">
  <img alt="Four satellite pictures. The steel mill of Burns Harbor in natural colour and in heat, where the furnaces glow yellow. The mill of Granite City at work and with its blast furnaces idle, when two hot spots disappear." src="results/figures/heat-from-space-light.svg">
</picture>

**Factory heat** asks whether satellites can tell how hard a factory works before its owner reports sales. I followed 1,016 steel mills, refineries, cement, lime and
glass plants in Landsat images since 1990 and rebuilt who owned each one at the time. The heat does follow real output (t = 5.5, on 469 factories I had not looked at before). It does
not predict the owners' stock returns.

| Signal | Built from | What came out |
|---|---|---|
| [**Factory heat**](results/BUILT_FROM_SCRATCH.md#factory-heat) | heat images of 1,016 factories from Landsat | follows real output, but shows no edge |
| [**Factory construction**](results/BUILT_FROM_SCRATCH.md#factory-construction) | images of 42,000 factories, forest turned into buildings | output grows after building (t = 17.7), but it shows no edge |
| [**Invention map**](results/BUILT_FROM_SCRATCH.md#the-invention-map) | patents that link companies working on the same things | 1.47% a month before costs until 2009, nothing after |
| [**Chart reader**](results/BUILT_FROM_SCRATCH.md#the-chart-reader) | a model that learns shapes in price charts | 1.30% a month before costs until 2009, nothing after |
| [**Ratio machine**](results/BUILT_FROM_SCRATCH.md#the-ratio-machine) | 1,872 accounting ratios made by rule | passed every check to 2016, then failed its final exam |
| [**Rewritten reports**](results/BUILT_FROM_SCRATCH.md#rewritten-annual-reports) | 31 years of annual reports, compared word by word | too weak, a trace among small companies |
| [**Follow the scientists**](results/BUILT_FROM_SCRATCH.md#follow-the-scientists) | places of work on scientific papers | no edge |
| [**Weather in the accounts**](results/BUILT_FROM_SCRATCH.md#weather-in-the-accounts) | daily weather of every US county | does not even predict profits |
| [**Oil tanks**](results/BUILT_FROM_SCRATCH.md#oil-tanks-a-side-study) (side study, not one of the 50) | shadows inside 241 tanks | follows the oil level (correlation 0.85), but not week by week |

## What I found

1. **Most edges are not strong enough to trust.** 39 of the 47, among them value, size and momentum, missed
   the bar. That does not prove they are zero.
2. **Edges fade.** 35 of the 47 earned less in 2010–2016 than in the years before. Ten were strong at first, and seven of
   those lost more than half of their return.
3. **Trading costs decide a lot.** Following industry leaders had the strongest evidence of all before costs, but
   it replaces about 80% of its stocks every month, and costs turn its gain into a loss.
4. **Unusual data is no shortcut.** I measured the heat of factories in satellite images, followed scientists changing jobs
   and compared annual reports word by word. [None of it shows an edge](results/BUILT_FROM_SCRATCH.md).
5. **Calendar rules did not work on the Nasdaq.** Owning it only from Monday to Friday, only on Mondays or only
   at night did not pass, and trading costs make all three worse.
6. **Two edges reached the locked years, and neither stands today.** They are below.

### The one that passed, until I attacked it

[Net operating assets](results/SECOND_BATCH.md#the-one-that-passed) is what a company
uses to run its business, such as stock, factories and unpaid bills from customers, minus what it owes in daily
business. Companies with a low figure for their size beat companies with a high one, also in the locked years: 0.99% a month (t = 4.23).

Then I [tried harder to break it](results/THIRD_BATCH.md#the-attack-on-net-operating-assets), with rules written beforehand.
It survived real costs, missing debt figures and buying only. It did not survive this question: does it pick good companies, or just good industries?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/stress-dark.svg">
  <img alt="Return per month of net operating assets in 2017–2025. As tested 0.99%, without technology companies 0.34% and inside 12 broad industries 0.16%. At least 0.49% was needed." src="results/figures/stress-light.svg">
</picture>

So I lowered its verdict. Over all 36 years it does work inside industries, but since 2017 most of its return came from choosing the right ones.

### The one that failed its final exam

The [ratio machine](results/THIRD_BATCH.md#the-one-that-came-closest) builds 1,872 ratios from company accounts and learns from the past which
ones matter. It passed every check on 1990–2016, with 0.81% a month (t = 4.97). On the locked years it made 0.43% (t = 1.09), most of it in 2024 alone.
Without locked years I would have reported it as a success.

<details>
<summary><b>See all 50 edges by outcome</b></summary>

<!-- outcomes -->
| Outcome | Edges | Which ones |
|---|---:|---|
| **Broken by a later test** | 1 | [Net operating assets](hypotheses/H023-net-operating-assets.md) |
| **Lost to costs** | 1 | [Industry leaders](hypotheses/H031-industry-leaders.md) |
| **Faded** | 8 | [Earnings-announcement premium](hypotheses/H011-announcement-premium.md), [Cash profitability](hypotheses/H024-cash-profitability.md), [Unusual trading volume](hypotheses/H029-unusual-volume.md), [Dividend month](hypotheses/H032-dividend-month.md), [Technology peers](hypotheses/H045-technology-peers.md), [Technology peers on a fine map](hypotheses/H046-technology-peers-fine-map.md), [Chart reader](hypotheses/H060-chart-reader.md), [Ratio machine](hypotheses/H064-ratio-machine.md) |
| **Too weak** | 36 | [Low beta](hypotheses/H001-low-beta.md), [Size](hypotheses/H002-size.md), [Value](hypotheses/H003-value.md), [Momentum 12-1](hypotheses/H004-momentum.md), [Short-term reversal](hypotheses/H005-short-term-reversal.md), [Gross profitability](hypotheses/H006-gross-profitability.md), [Asset growth](hypotheses/H007-asset-growth.md), [Accruals](hypotheses/H008-accruals.md), [Net share issuance](hypotheses/H009-net-share-issuance.md), [Post-earnings drift](hypotheses/H010-earnings-drift.md), [Idiosyncratic volatility](hypotheses/H012-idiosyncratic-volatility.md), [Lottery stocks (MAX)](hypotheses/H013-max-lottery.md), [52-week high](hypotheses/H014-52-week-high.md), [Industry momentum](hypotheses/H015-industry-momentum.md), [Return seasonality](hypotheses/H016-return-seasonality.md), [Nasdaq: Monday's open to Friday's close](hypotheses/H020-nasdaq-week-without-weekend.md), [Nasdaq: Monday's open to Monday's close](hypotheses/H021-nasdaq-monday.md), [Nasdaq: hold it only at night](hypotheses/H022-nasdaq-night.md), [Research spending](hypotheses/H025-research-spending.md), [Improving companies (F-score)](hypotheses/H026-improving-companies.md), [Risk of failure](hypotheses/H027-failure-risk.md), [Hard-to-trade stocks](hypotheses/H028-illiquidity.md), [Long-term reversal](hypotheses/H030-long-term-reversal.md), [Stock splits](hypotheses/H033-stock-splits.md), [New listings](hypotheses/H034-new-listings.md), [Turn of the month](hypotheses/H035-turn-of-the-month.md), [Factory heat from space](hypotheses/H040-factory-heat.md), [Factory construction from space](hypotheses/H042-factory-construction.md), [Technology peers in other industries](hypotheses/H047-technology-peers-other-industries.md), [Technology peers over a year](hypotheses/H048-technology-peers-slow.md), [Follow the scientists](hypotheses/H050-follow-the-scientists.md), [Rewritten reports](hypotheses/H055-rewritten-reports.md), [Rewritten in their own words](hypotheses/H056-own-words.md), [Bad words slipped in](hypotheses/H057-bad-words-slipped-in.md), [Quiet rewriting](hypotheses/H058-quiet-rewriting.md), [Weather in the accounts](hypotheses/H061-weather-in-the-accounts.md) |
| **Did not hold on new years** | 3 | [Net share issuance, every stock counted equally](hypotheses/H017-net-share-issuance-equal-weight.md), [Post-earnings drift, every stock counted equally](hypotheses/H018-earnings-drift-equal-weight.md), [One edge made of all 16](hypotheses/H019-combined-edge.md) |
| **Too little data** | 1 | [S&P 500 changes](hypotheses/H036-sp500-changes.md) |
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
some of them. One private output also showed later averages of a few famous signals by mistake, which is
[on record](docs/TESTING_PROTOCOL.md#changelog) and decided nothing. The usual costs leave out commissions, the effect of large orders on prices and the
fee for borrowing stocks; those were only tested for net operating assets. And "none stands" does not mean
that all of them are zero: a real but weak edge can miss a strict bar.

## What I built

`edgetest` is a Python engine that takes an idea from raw prices to a verdict:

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
| **Unusual data** | signals built from public sources: [satellite images of factories](scripts/heat/README.md), patents, scientists changing jobs, weather and the [text of annual reports](scripts/reports/README.md) |
| **Machine learning** | a model that reads price charts and one that weighs 1,872 accounting ratios, both trained only on the past and refitted every year |
| **Software** | a test suite on simulated data that runs on every push, settings kept apart from code, one command for a whole batch |

## Explore the project

| If you want | Go to |
|---|---|
| the signals I built from satellites, patents and text | [built from scratch](results/BUILT_FROM_SCRATCH.md) |
| all the numbers and charts | [results](results/README.md) |
| one edge in detail | [`hypotheses/`](hypotheses/README.md), one file per edge |
| the rules | [testing protocol](docs/TESTING_PROTOCOL.md) |
| the plan | [research plan](docs/RESEARCH_PLAN.md) |
| the code | [`src/edgetest/`](src/edgetest/README.md), with its [settings](configs/) and [tests](tests/) |

## Run it yourself

No licensed data is needed for this. The demo puts one planted edge and one useless one through the full exam on a
simulated market, in under a minute. All tests together take about 20 minutes, most of
it for a simulated final exam. `pytest --ignore=tests/test_final_exam.py` leaves that one out.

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
