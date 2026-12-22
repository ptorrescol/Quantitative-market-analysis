# Do stock-market edges survive an honest test?

[![tests](https://github.com/ptorrescol/Quantitative-market-analysis/actions/workflows/tests.yml/badge.svg)](https://github.com/ptorrescol/Quantitative-market-analysis/actions/workflows/tests.yml)

Finance research has published hundreds of "edges": simple rules, such as buying
cheap stocks or recent winners, that seem to beat the market. Many of them look good
only because someone tried many ideas and kept the best one.

This project tests well-known edges on US stocks with one set of rules, written down
before looking at the results. Every result is published, including the failures.

## What we found so far

**We tested 16 famous edges on 1990–2016. None of them passed.**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="results/figures/hurdle-dark.svg">
  <img alt="Bar chart of the t-statistic of 16 edges. The highest is the earnings-announcement premium at 2.92, below the required 3." src="results/figures/hurdle-light.svg">
</picture>

- **Closest to passing:** accruals. Known factors don't explain it and it survives
  trading costs, but the evidence is not strong enough and it faded after 2009.
- **Once there, now gone:** the earnings-announcement premium. It was strong in
  1990–2009 and earned nothing in 2010–2016.
- **A general pattern:** 12 of the 16 edges earned less in 2010–2016 than before.

"Not shown" means the evidence is too weak to call the edge real. It does not mean
the edge is proven to be zero.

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

\*In stocks large enough to trade. All returns are averages for buying one group of stocks
and selling the opposite group.

**[Read the full results](results/README.md)**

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
   passes everything else gets one try on those years. No edge has earned it yet, so they
   are still sealed.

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
| [`results/`](results/README.md) | the results of all 16 edges, with charts |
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
- [ ] Test a second batch: [20 ideas are registered](docs/NEXT_BATCH.md), including three on the Nasdaq
- [ ] Give the final exam on 2017 onwards to any edge that qualifies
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
