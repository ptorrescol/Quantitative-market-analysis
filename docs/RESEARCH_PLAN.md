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

### Phase 0: Setup
- Repository structure, test framework, CI on synthetic data.
- Dedicated Python environment on the cluster (never touching the database's
  production environments), DuckDB version compatible with the shared file.

### Phase 1: Exploratory data analysis (results kept private)
The EDA answers questions that decide the protocol's open parameters:
- Coverage: number of securities and firms per year; first and last dates of
  every table; actual names of SQL objects.
- Quality: missing returns, negative (quote-based) prices, duplicate keys,
  extreme returns, gaps in trading days.
- Delistings: how delisting returns appear in CRSP v2 daily returns, and how
  many are missing.
- Fundamentals: RDQ coverage by year, distribution of the lag from period end
  to report date, coverage of key items (assets, equity, earnings, sales).
- Linking: share of CRSP common stocks with a Compustat link per year, by link
  type, and how often one company quarter maps to several securities.
- Universe: size of the investable universe per year after the default filters.

The EDA code is public; its outputs (tables, firm-level plots) stay in the
private folder. Its conclusions are written into the protocol as frozen choices.

### Phase 2: Testing infrastructure
Point-in-time panel builder, universe filters, portfolio engine, statistics
library, holdout seal, registry. Built test-first; must pass the synthetic
planted-edge and synthetic-null checks.

### Phase 3: Calibration on known answers
Rebuild market, size, value, profitability, investment and momentum factors
and compare them with published factor returns. Replicate the classic
anomalies and compare with published t-statistics. Only once this matches do
we trust the pipeline.

### Phase 4: Testing edges
One registration per edge, in the order below. Each ends with a verdict.

### Phase 5: Synthesis
Multiple-testing adjustment across all edges, a scorecard, post-publication
decay analysis, and a written report.

## Candidate edges

Ordered roughly from "calibration" to "contested". Each becomes a registration
in `hypotheses/` before it is tested.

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
15. Industry momentum (Moskowitz and Grinblatt 1999) with GICS history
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

## Compute etiquette
All real-data work runs on the university cluster through Slurm batch jobs on
the CPU partition, with modest requests sized from previous runs, small-sample
tests first, and read-only access to the shared database.
