# Do stock-market edges survive an honest test?

[![tests](https://github.com/ptorrescol/Quantitative-market-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/ptorrescol/Quantitative-market-analysis/actions/workflows/tests.yml)

Finance research has published hundreds of "edges": simple rules, such as buying
cheap stocks or recent winners, that seem to beat the market. Many of them look good
only because someone tried many ideas and kept the best one.

This project tests well-known edges on US stocks with one set of rules, written down
before looking at the results. Every result is published, including the failures.

## What we found so far

**We tested 36 ideas. One passed every check, including years we had locked away.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/noa-dark.svg">
  <img alt="Average monthly return of net operating assets: 0.84% in 1990–2009, 0.42% in 2010–2016 and 0.99% in the locked years 2017–2025." src="results/figures/noa-light.svg">
</picture>

- **The one that passed:** [net operating assets](results/SECOND_BATCH.md#the-one-that-passed). Companies with
  little tied up in their business beat companies with a lot. After costs it earned 0.90% a month in
  2017–2025. It leans on technology companies, and real costs are higher than the ones we count.
- **Good on paper, lost to costs:** industry leaders had the highest score, but trades too much.
- **Once there, now gone:** the earnings-announcement premium, cash profitability, unusual trading volume and
  the dividend month faded after 2009.
- **No luck with the Nasdaq calendar:** buying on Monday and selling on Friday, trading only Mondays and
  holding only at night all failed.
- **Still open:** two ideas could not be judged yet, because one signal has too few complete months.

"Not shown" means the evidence is too weak to call the edge real. It does not mean
the edge is proven to be zero.

### Second batch

<!-- results2 -->
| Edge | Return per month | t | After costs* | Verdict |
|---|---:|---:|---:|---|
| [Industry leaders](hypotheses/H031-industry-leaders.md) | 1.07% | 5.00 | 0.18% | Lost to costs |
| [Dividend month](hypotheses/H032-dividend-month.md) | 0.29% | 4.88 | −0.28% | Decayed |
| [Net operating assets](hypotheses/H023-net-operating-assets.md) | 0.73% | 4.02 | 0.61% | **Real and tradable** |
| [Unusual trading volume](hypotheses/H029-unusual-volume.md) | 0.47% | 3.32 | −0.58% | Decayed |
| [Cash profitability](hypotheses/H024-cash-profitability.md) | 0.77% | 3.02 | 0.58% | Decayed |
| [Research spending](hypotheses/H025-research-spending.md) | 0.83% | 2.34 | 0.50% | Not shown |
| [Turn of the month](hypotheses/H035-turn-of-the-month.md) | 0.064% a day | 2.05 | −0.77% | Not shown |
| [S&P 500 changes](hypotheses/H036-sp500-changes.md) | 1.09% | 1.82 | 0.19% | Too little data |
| [Nasdaq: hold it only at night](hypotheses/H022-nasdaq-night.md) | 1.04% | 1.71 | −14.76% | Not shown |
| [Risk of failure](hypotheses/H027-failure-risk.md) | 0.75% | 1.53 | 0.12% | Not shown |
| [Improving companies (F-score)](hypotheses/H026-improving-companies.md) | 0.61% | 1.20 | −0.07% | Not shown |
| [Hard-to-trade stocks](hypotheses/H028-illiquidity.md) | 0.31% | 1.19 | 0.24% | Not shown |
| [Long-term reversal](hypotheses/H030-long-term-reversal.md) | 0.38% | 1.19 | 0.12% | Not shown |
| [Stock splits](hypotheses/H033-stock-splits.md) | 0.10% | 0.54 | 0.05% | Not shown |
| [New listings](hypotheses/H034-new-listings.md) | 0.06% | 0.26 | −0.04% | Not shown |
| [Nasdaq: Monday's open to Friday's close](hypotheses/H020-nasdaq-week-without-weekend.md) | −0.07% | −0.55 | −3.11% | Not shown |
| [Nasdaq: Monday's open to Monday's close](hypotheses/H021-nasdaq-monday.md) | −0.047% a day | −1.37 | −2.96% | Not shown |
<!-- /results2 -->

Three more ideas came from the first batch and can only be judged on 2017 onwards: one was not supported and
two are waiting. **[Read the second batch results](results/SECOND_BATCH.md)**

### First batch

None of the 16 passed. **[Read the first batch results](results/README.md)**

<details>
<summary>Show the 16 edges</summary>

<!-- results -->
| Edge | Return per month | t | After costs* | Verdict |
|---|---:|---:|---:|---|
| [Earnings-announcement premium](hypotheses/H011-announcement-premium.md) | 0.41% | 2.92 | −0.24% | Decayed |
| [Accruals](hypotheses/H008-accruals.md) | 0.74% | 2.72 | 0.54% | Not shown |
| [Low beta](hypotheses/H001-low-beta.md) | 1.01% | 2.09 | 0.76% | Not shown |
| [Post-earnings drift](hypotheses/H010-earnings-drift.md) | 0.44% | 2.07 | 0.29% | Not shown |
| [Return seasonality](hypotheses/H016-return-seasonality.md) | 0.52% | 2.05 | −0.18% | Not shown |
| [Gross profitability](hypotheses/H006-gross-profitability.md) | 0.47% | 1.85 | 0.34% | Not shown |
| [Momentum 12-1](hypotheses/H004-momentum.md) | 0.83% | 1.69 | 0.52% | Not shown |
| [Net share issuance](hypotheses/H009-net-share-issuance.md) | 0.34% | 1.56 | 0.25% | Not shown |
| [Idiosyncratic volatility](hypotheses/H012-idiosyncratic-volatility.md) | 0.47% | 1.03 | −0.36% | Not shown |
| [Asset growth](hypotheses/H007-asset-growth.md) | 0.15% | 0.67 | 0.05% | Not shown |
| [Lottery stocks (MAX)](hypotheses/H013-max-lottery.md) | 0.29% | 0.66 | −0.40% | Not shown |
| [Size](hypotheses/H002-size.md) | 0.14% | 0.47 | 0.06% | Not shown |
| [Industry momentum](hypotheses/H015-industry-momentum.md) | 0.05% | 0.22 | −0.28% | Not shown |
| [52-week high](hypotheses/H014-52-week-high.md) | 0.06% | 0.10 | −0.49% | Not shown |
| [Value](hypotheses/H003-value.md) | −0.01% | −0.02 | −0.21% | Not shown |
| [Short-term reversal](hypotheses/H005-short-term-reversal.md) | −0.16% | −0.62 | −0.96% | Not shown |
<!-- /results -->

</details>

\*In stocks large enough to trade. All returns are averages for buying one group of stocks
and selling the opposite group.

## How an edge is tested

```mermaid
flowchart LR
    A["Write down<br>the prediction"] --> B["1990–2009<br>is it strong?"]
    B --> C["2010–2016<br>does it last?"]
    C --> D["Try to<br>break it"]
    D --> E["2017 onwards<br>one final exam"]
    E --> F["Verdict"]
```

1. **Predict first.** Each edge gets a file saying what should happen and how it will be
   measured, committed before the test runs.
2. **Set a high bar.** The return needs a t-statistic of at least 3, instead of the usual 2,
   because testing many ideas produces lucky winners.
3. **Try to break it.** Trading costs, known factors, lucky months, single firms and
   industries, failed companies, and one month of delay.
4. **Lock away the last years.** The code cannot read data from 2017 onwards. An edge that
   passes everything else gets one try on those years. So far
   [two have been opened](hypotheses/UNSEAL_LOG.md).

The exact rules are in the [testing protocol](docs/TESTING_PROTOCOL.md).

## Why trust the code

- **It reproduces published results.** Seven standard factors rebuilt from raw data match
  Kenneth French's published ones, with correlations from 0.956 to above 0.999.
- **It is tested on fake markets** where the right answer is known. It finds planted edges,
  gives false alarms about 5% of the time at the 5% level, and does not fall for data that
  was not public yet.
- **Changes are on record.** The rules have been changed after seeing a result, and each
  change is dated and explained in the [changelog](docs/TESTING_PROTOCOL.md#changelog).

## Where things are

| Folder | What is in it |
|---|---|
| [`results/`](results/README.md) | the results of the [first](results/README.md) and [second](results/SECOND_BATCH.md) batch, with charts |
| [`hypotheses/`](hypotheses/README.md) | one file per edge: the prediction, then the result |
| [`docs/`](docs/) | the [testing protocol](docs/TESTING_PROTOCOL.md), the [research plan](docs/RESEARCH_PLAN.md) and the [second batch](docs/NEXT_BATCH.md) |
| [`src/edgetest/`](src/edgetest/README.md) | the testing engine |
| [`configs/`](configs/) | the fixed numbers of the protocol and the data columns used |
| [`tests/`](tests/) | tests of the engine, on simulated data only |

## What is done and what comes next

- [x] Write the rules
- [x] Build the engine and test it on simulated markets
- [x] Match the published factors
- [x] Test the first 16 edges
- [x] Test a [second batch of 20 ideas](results/SECOND_BATCH.md)
- [x] Give the final exam on 2017 onwards to the edge that qualified
- [ ] Run a [third batch](docs/THIRD_BATCH.md): try harder to break net operating assets, judge the two ideas
  that are waiting, and test new ideas
- [ ] Write the final report

## Run it yourself

The tests need no real data:

```
pip install -e ".[dev]"
pytest
```

Running the edges needs your own licence for CRSP and Compustat. See the
[engine guide](src/edgetest/README.md).

## Data

Prices come from CRSP and company accounts from Compustat, both through WRDS. They are
licensed, so this repository holds no raw or company-level data, only code, methods and
summary results.

This is a research project, not investment advice. The code is under the [MIT licence](LICENSE).
