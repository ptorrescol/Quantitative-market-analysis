# Research plan

## Question

Which documented stock-market edges are real, which are statistical accidents,
and which were real once but have since disappeared? Each edge is tested under
one fixed, pre-committed protocol ([TESTING_PROTOCOL.md](TESTING_PROTOCOL.md))
on US equity data from CRSP (prices and returns) and Compustat (quarterly
fundamentals, as first reported).

## Why this is worth doing

The literature disagrees. Hou, Xue and Zhang (2020) find that most of 452
anomalies fail once microcaps are handled properly; Jensen, Kelly and Pedersen
(2023) argue most do replicate; McLean and Pontiff (2016) find returns fall by
about half after publication. This project tests a curated set of edges with one
protocol and reports every result, including the failures.

## What the data can and cannot test

| Available | Not available |
|---|---|
| Daily CRSP prices, returns, volume, bid/ask, shares, delistings, distributions | Analyst forecasts (IBES) |
| Quarterly Compustat fundamentals, as first reported, with report dates | Options, short interest, intraday data |
| Historical S&P 500 membership, GICS industries | Institutional holdings (13F) |

So the candidate list below sticks to edges buildable from prices and
quarterly accounting data.

## Phases

| Phase | What it involves | State |
|---|---|---|
| 1. Rules | Write the testing protocol and explore the data to fix its open choices (the exploration is not published) | done |
| 2. Engine | Build the code and test it on simulated markets with known answers | done |
| 3. Factor check | Rebuild seven standard factors and compare them with the published ones | done |
| 4. Testing | One registration per edge, then the test and a verdict | 36 ideas in two batches done, two of them waiting for their final exam; more to come |
| 5. Report | Study how edges fade after publication and write it all up | to do |

The results so far are in [results/](../results/README.md).

## Candidate edges

This is the list the project started from, ordered roughly from "calibration" to "contested".

- **1 to 16** were the [first batch](../results/FIRST_BATCH.md).
- **17 and 19** were partly covered in the [second batch](../results/SECOND_BATCH.md), which added other ideas
  ([its plan](SECOND_BATCH_PLAN.md)). The January effect has not been tested.
- **18** has not been tested.
- What comes next is in the [third batch](THIRD_BATCH.md).

**Calibration set (expected to replicate; used to validate the pipeline)**
1. Market beta (the flat security market line / betting-against-beta)
2. Size (Banz 1981): a good candidate for *decayed*
3. Value: book-to-market, earnings-to-price, cash-flow-to-price
4. Momentum 12-1 (Jegadeesh and Titman 1993), including crash behaviour
5. Short-term reversal 1-month (Jegadeesh 1990)

**Fundamental edges**
6. Gross profitability (Novy-Marx 2013) and operating profitability
7. Asset growth / investment (Cooper, Gulen and Schill 2008)
8. Accruals (Sloan 1996)
9. Net share issuance (Pontiff and Woodgate 2008)
10. Post-earnings-announcement drift using standardised unexpected earnings
    from a seasonal random walk (Bernard and Thomas 1989)
11. Earnings-announcement premium (Frazzini and Lamont 2007)

**Price and trading edges**
12. Idiosyncratic volatility (Ang, Hodrick, Xing and Zhang 2006)
13. MAX / lottery stocks (Bali, Cakici and Whitelaw 2011)
14. 52-week high (George and Hwang 2004)
15. Industry momentum (Moskowitz and Grinblatt 1999)
16. Return seasonality (Heston and Sadka 2008)

**Event and calendar edges (likely candidates for *false* or *decayed*)**
17. S&P 500 inclusion and deletion effects
18. Dividend initiations and ex-dividend day behaviour
19. January effect, turn-of-the-month, day-of-the-week

**Later: own ideas.** Once the pipeline is proven, new ideas go through exactly
the same registration and hurdles, with the extra penalty that they count as
new trials in the multiple-testing correction.

## What "done" looks like for each edge
- A frozen registration committed before testing.
- A reproducible run (commit, data snapshot, config, seed).
- The full battery from the protocol, all reported.
- A verdict from the fixed scale, with a one-paragraph justification.
