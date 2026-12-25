# The edges

One file per edge. The top part was committed before the test ran: the prediction, the
reason behind it, the exact test and what would prove it wrong. The result was added at
the bottom afterwards.

<!-- index -->
| ID | Edge | t, 1990–2016 | Verdict |
|---|---|---:|---|
| H001 | [Low beta](H001-low-beta.md) | 2.09 | Too weak |
| H002 | [Size](H002-size.md) | 0.47 | Too weak |
| H003 | [Value](H003-value.md) | −0.02 | Too weak |
| H004 | [Momentum 12-1](H004-momentum.md) | 1.69 | Too weak |
| H005 | [Short-term reversal](H005-short-term-reversal.md) | −0.62 | Too weak |
| H006 | [Gross profitability](H006-gross-profitability.md) | 1.85 | Too weak |
| H007 | [Asset growth](H007-asset-growth.md) | 0.67 | Too weak |
| H008 | [Accruals](H008-accruals.md) | 2.72 | Too weak |
| H009 | [Net share issuance](H009-net-share-issuance.md) | 1.56 | Too weak |
| H010 | [Post-earnings drift](H010-earnings-drift.md) | 2.07 | Too weak |
| H011 | [Earnings-announcement premium](H011-announcement-premium.md) | 2.92 | Faded |
| H012 | [Idiosyncratic volatility](H012-idiosyncratic-volatility.md) | 1.03 | Too weak |
| H013 | [Lottery stocks (MAX)](H013-max-lottery.md) | 0.66 | Too weak |
| H014 | [52-week high](H014-52-week-high.md) | 0.10 | Too weak |
| H015 | [Industry momentum](H015-industry-momentum.md) | 0.22 | Too weak |
| H016 | [Return seasonality](H016-return-seasonality.md) | 2.05 | Too weak |
<!-- /index -->

"Too weak" is the level called *False* in the protocol: the main test was missed, which is
not proof that the edge is zero. "Faded" is called *Decayed* there. See the [full results](../results/FIRST_BATCH.md).

## Second batch

<!-- index2 -->
| ID | Edge | t, to 2016 | Verdict |
|---|---|---:|---|
| H017 | [Net share issuance, every stock counted equally](H017-net-share-issuance-equal-weight.md) | 1.62 (2017–2025) | Did not hold on new years |
| H018 | [Post-earnings drift, every stock counted equally](H018-earnings-drift-equal-weight.md) | – | Waiting for its exam |
| H019 | [One edge made of all 16](H019-combined-edge.md) | – | Waiting for its exam |
| H020 | [Nasdaq: Monday's open to Friday's close](H020-nasdaq-week-without-weekend.md) | −0.55 | Too weak |
| H021 | [Nasdaq: Monday's open to Monday's close](H021-nasdaq-monday.md) | −1.37 | Too weak |
| H022 | [Nasdaq: hold it only at night](H022-nasdaq-night.md) | 1.71 | Too weak |
| H023 | [Net operating assets](H023-net-operating-assets.md) | 4.02 | **Passed every check** |
| H024 | [Cash profitability](H024-cash-profitability.md) | 3.02 | Faded |
| H025 | [Research spending](H025-research-spending.md) | 2.34 | Too weak |
| H026 | [Improving companies (F-score)](H026-improving-companies.md) | 1.20 | Too weak |
| H027 | [Risk of failure](H027-failure-risk.md) | 1.53 | Too weak |
| H028 | [Hard-to-trade stocks](H028-illiquidity.md) | 1.19 | Too weak |
| H029 | [Unusual trading volume](H029-unusual-volume.md) | 3.32 | Faded |
| H030 | [Long-term reversal](H030-long-term-reversal.md) | 1.19 | Too weak |
| H031 | [Industry leaders](H031-industry-leaders.md) | 5.00 | Lost to costs |
| H032 | [Dividend month](H032-dividend-month.md) | 4.88 | Faded |
| H033 | [Stock splits](H033-stock-splits.md) | 0.54 | Too weak |
| H034 | [New listings](H034-new-listings.md) | 0.26 | Too weak |
| H035 | [Turn of the month](H035-turn-of-the-month.md) | 2.05 | Too weak |
| H036 | [S&P 500 changes](H036-sp500-changes.md) | 1.82 | Too little data |
<!-- /index2 -->

"Passed every check" is called *Real and tradable* in the protocol, and "Lost to costs" *Fragile*.
"Waiting for its exam": the final exam on 2017 onwards could not be given yet, because one signal has too
few complete months. See the [second batch results](../results/SECOND_BATCH.md).

What the 20 ideas are and how they are judged: [second batch](../docs/SECOND_BATCH_PLAN.md).

## Notes
Each file also gives the sample and publication dates of the original paper. Those of H003,
H006, H007 and H008 have been checked against the papers; the others still need checking. No
verdict depends on them.

## Other files
- [REGISTRY.md](REGISTRY.md): every test ever run on real data, including secondary versions.
  The count matters, because the more you test, the more lucky winners you get.
- [UNSEAL_LOG.md](UNSEAL_LOG.md): every time the data from 2017 onwards was opened.
- [TEMPLATE.md](TEMPLATE.md): the form for a new edge.
