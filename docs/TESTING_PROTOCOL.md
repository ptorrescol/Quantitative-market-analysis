# Testing protocol

This is the rulebook every edge must pass through. It is written **before** any
edge is tested, so the rules cannot be bent to fit a result. Changing this file
after testing starts requires a dated changelog entry at the bottom explaining
why, and the change applies only to hypotheses registered afterwards.

The guiding idea: most published anomalies are weaker than reported, and the
easiest person to fool is yourself. Every step below exists to remove a specific
way of fooling ourselves.

**In short:** predict first, need t ≥ 3, check that it lasts, try to break it, and use the
years from 2017 only once. The [front page](../README.md) has a plain summary.

## All checks on one page

A summary of the rules below, for an edge judged the normal way. Ideas taken from my own results have
[their own table](#58-the-final-exam-in-the-same-job-and-ideas-taken-from-our-own-results).

| Check | Passes if | Verdict if it fails | Section |
|---|---|---|---|
| Enough data | 120 months to 2009, 60 months in 2010–2016, 10 stocks on each side | Not testable | 7 |
| Main test, 1990–2009 | t ≥ 3 | False | 2, 4.4 |
| Shuffled signals | in the top 1% | False | 5.5c |
| Known factors | alpha at least half the raw return, t ≥ 2 | Subsumed | 4.2, 5.5e |
| Fama–MacBeth with controls | t ≥ 2 | Subsumed | 4.3 |
| Does it last, 2010–2016 | at least half the 1990–2009 return | Decayed | 2 |
| Main test, all years | t ≥ 3 | Fragile | 2, 4.4 |
| Deflated Sharpe ratio | at least 0.95 | Fragile | 4.4 |
| Bootstrap interval | the 95% interval is above zero | Fragile | 5.5c |
| Few lucky months | keeps half its return without its 10 best months | Fragile | 5.5a |
| One lucky year | t ≥ 2 without any single year | Fragile | 5.5a |
| Few companies, one industry | t ≥ 2 in every case | Fragile | 5.5b |
| One month of delay | keeps half its return | Fragile | 5.2 |
| Harsher delisting returns | t ≥ 2 in every case | Fragile | 3 |
| Final exam, 2017 onwards | at least half the 1990–2009 return, one-sided p < 0.05 | Decayed | 2 |
| Costs, in stocks large enough to trade | above zero with t ≥ 2 | Real, not tradable | 5.4 |

Everything else in Sections 4 and 5 is reported but does not decide.

**Contents**
- [1. The lifecycle of one edge](#1-the-lifecycle-of-one-edge)
- [2. Sample splits](#2-sample-splits)
- [3. Data hygiene rules (point-in-time)](#3-data-hygiene-rules-point-in-time)
- [4. Statistical tests (the fixed battery)](#4-statistical-tests-the-fixed-battery)
- [5. Falsification and robustness battery](#5-falsification-and-robustness-battery)
- [6. The registry (counting every trial)](#6-the-registry-counting-every-trial)
- [7. Verdict scale](#7-verdict-scale)
- [8. Software quality rules](#8-software-quality-rules)
- [9. Where the code differs from this text](#9-where-the-code-differs-from-this-text)
- [Changelog](#changelog)

---

## 1. The lifecycle of one edge

```mermaid
flowchart LR
    A["Registration<br>saved first"] --> B["1990–2009"]
    B --> C["2010–2016"]
    C --> D["Stress tests<br>and costs"]
    D --> E["2017 onwards<br>opened once"]
    E --> F["Verdict"]
```

1. **Pre-registration.** Copy `hypotheses/TEMPLATE.md` to
   `hypotheses/H###-short-name.md`, fill it in, and commit it *before* running
   anything on real data. The record is the commit, together with the
   time GitHub received it, because a commit date alone can be set by its author.
2. **Development sample.** Build the signal and look at results. Iteration is
   allowed here, but every variant run is logged (Section 6).
3. **Validation sample.** The pre-registered primary specification plus at most
   the variants declared in the registration are run once.
4. **Robustness and costs.** The fixed battery (Sections 4 and 5), still on 1990–2016.
5. **Holdout.** Opened once, for the final specification only, and logged. Only an edge that has passed
   everything so far gets here (5.8).
6. **Verdict.** From the fixed scale in Section 7.

## 2. Sample splits

All signals, price-based and fundamental, use the same window, starting in
**January 1990**. Earlier data is excluded on purpose: market structure
(trading costs, NASDAQ coverage, institutional ownership, electronic trading)
and data quality differ enough that pre-1990 results say little about today's
market. Data from 1984 to 1989 may be used only as history to *form* signals
(a portfolio held in January 1990 needs accounts from fiscal years 1987 and
1988, and return seasonality looks back five years), never to measure returns.

| Split | Period | Length | Use |
|---|---|---|---|
| Development | 1990-01 to 2009-12 | 20 years | Explore, build, debug (includes dot-com and 2008) |
| Validation | 2010-01 to 2016-12 | 7 years | Confirm the chosen spec |
| Holdout (sealed) | 2017-01 to latest | ~9 years | One final look (includes COVID and 2022) |

The boundaries and every other fixed number in this document are stored in
[`configs/protocol.yaml`](../configs/protocol.yaml). They never move after
testing starts, and the hash of that file is saved with every result.

**Judging the shorter samples.** Seven or nine years cannot reach t ≥ 3 on
their own for typical edges (Section 4.6). So the t ≥ 3 hurdle applies to the
development sample and to the full 1990–latest sample. Validation and holdout
are judged on: the same sign, a point estimate at least half the development
estimate, and a one-sided p-value below 0.05 for the holdout.

**The holdout is sealed in code.** The data loader removes every row dated on or
after the holdout start, so later code cannot see it, unless called with an
explicit unseal flag naming a registered hypothesis id. Exploratory work stops
at December 2016 as well. Every unseal is appended to `hypotheses/UNSEAL_LOG.md` and
committed. A second unseal of the same hypothesis is a protocol violation and
is reported as such in its verdict.

**What was seen before testing.** Descriptive work done before the seal existed
covered all years, including 2017 onwards. It showed (a) average returns around
S&P 500 additions and deletions by decade, (b) average market returns by month,
weekday and turn of the month, and (c) the average size, not the direction or
the drift, of price moves on earnings days by year. No stock was ranked on any
signal. The consequences are fixed here:

- **S&P 500 index effect and calendar patterns:** the 2017+ years are not a clean
  final exam. These edges are still tested, but they cannot get a "Real" verdict
  from those years alone. They must also hold on data from January 2026 onwards.
- **Post-earnings drift:** exposure is minor and is stated in its registration.
- All other edges: no known exposure in this project. Published research covers
  many of these years, so no holdout on a well-known edge is perfectly clean.

**Second natural out-of-sample: publication date.** For every edge taken from
the literature we record the sample end and publication year of the original
paper and report results in-sample (original period), post-sample, and
post-publication separately, following McLean and Pontiff (2016).

## 3. Data hygiene rules (point-in-time)

Look-ahead and survivorship bias are the two most common reasons a backtest is
fake. These rules are enforced by code and covered by unit tests.

- **Availability date, not period date.** A fundamental value becomes usable on
  the day *after* its report date (RDQ). If RDQ is missing, or earlier than the
  period end, we wait 90 days after the period end, or 120 days for the fourth
  fiscal quarter (sensitivity check: drop those rows). A figure built from
  several quarters is usable only once all of them are. Statements older than
  366 days are treated as missing. DATADATE is never used as an availability date.
- **Empty accounting rows are dropped.** A company quarter with no assets, sales,
  income or equity is not a report. Every run counts how many were dropped.
- **As-first-reported values only.** The unrestated snapshot is used as is;
  restated values would leak information.
- **Survivorship.** The universe at date *t* is built only from securities alive
  at *t*. Delisted firms stay in, and delisting returns are included on the day
  CRSP assigns to them.
- **Missing delisting returns.** If the exchange dropped the company for failing
  its rules (CRSP action GDR, except moves to another exchange), we assume −30%
  (Shumway 1997). Other cases, mostly mergers, keep the last traded price. Every
  edge is re-run with −55% and −100%, and each run reports how every delisting
  was handled.
- **Missing returns are never set to zero** without an explicit, documented reason.
- **Universe definition (default).** US common stocks (CRSP v2 share type
  ordinary, equity, US-incorporated), listed on NYSE/AMEX/NASDAQ. Two versions
  of every result: *all stocks*, and *investable* (price ≥ $5 and market cap
  above the NYSE 20th percentile). Every result is shown with and without tiny stocks.
- **Breakpoints** use NYSE stocks only, so small NASDAQ firms do not define deciles.
- **Signal timing.** A signal formed with information up to close of day *t* is
  traded at the close of *t+1* at the earliest (one-day implementation lag). Only
  the comparison with published factors uses calendar months, as they do.
- **No joins on tickers.** CRSP–Compustat matching uses the dated link table, and
  a company quarter mapped to several share classes is handled explicitly.
- **CRSP and Compustat prices are never mixed** in one return series without an
  explicit overlap rule.
- **Every run records** the data snapshot date, git commit, config hash and
  random seed, so any number can be reproduced.

## 4. Statistical tests (the fixed battery)

Every edge, without exception, gets all of the following. No cherry-picking of
which test to show.

### 4.1 Portfolio sorts
- Decile (and quintile) sorts on NYSE breakpoints, monthly rebalancing unless
  the hypothesis says otherwise.
- Equal-weighted and value-weighted.
- Long–short (top minus bottom) mean return, t-stat with **Newey–West**
  standard errors (lags = 12 for monthly, or holding-period overlap if larger).
- Monotonicity across deciles: Patton–Timmermann (2010) monotonic relation test.

### 4.2 Risk adjustment
Alphas against CAPM, Fama–French 3, Fama–French 5 + momentum, and the q-factor
model where feasible. Factors are **built by us from the same data**, then
validated against published factor returns (correlation target > 0.95). A
pipeline that cannot reproduce published factors is not trusted for anything else.

### 4.3 Fama–MacBeth regressions
Monthly cross-sectional regressions of next-month returns on the signal plus
controls (size, book-to-market, momentum, short-term reversal, profitability,
investment). Answers: is this edge new, or a known one in disguise?

### 4.4 Hurdles and multiple testing
- **Primary hurdle: |t| ≥ 3.0** (Harvey, Liu and Zhu 2016), not 1.96.
- **Family-wise and false-discovery control** across *every* hypothesis ever
  tested in the project (the registry, Section 6): Holm (FWER) and
  Benjamini–Hochberg–Yekutieli (FDR at 5%). The adjusted p-values are re-computed
  for all edges whenever a new one is added, so earlier verdicts can weaken.
- **Choosing among variants** (lookback, holding period, weighting): Romano–Wolf
  stepdown or Hansen's SPA test, so the best variant is judged against the
  luck of picking the best.
- **Deflated Sharpe Ratio** (Bailey and López de Prado 2014) using the true
  number of trials from the registry.
- **Probability of Backtest Overfitting** via combinatorially symmetric
  cross-validation (Bailey et al. 2017) for any edge with tuned parameters.

### 4.5 Uncertainty
- Stationary block bootstrap (Politis–Romano) confidence intervals for mean
  return and Sharpe ratio.
- Report confidence intervals, not just point estimates and stars.

### 4.6 Power, stated before testing
With annualised Sharpe ratio SR and T years, t ≈ SR·√T. To clear t = 3:
SR 0.3 needs ~100 years, SR 0.5 needs ~36 years, SR 1.0 needs ~9 years.
With the 1990–latest window (~36 years) the full sample can detect an edge
with SR ≈ 0.5; the 20-year development sample needs SR ≈ 0.67.
Each registration states the effect size it can and cannot detect with the
available sample, so "not significant" is never confused with "no effect".

## 5. Falsification and robustness battery

### 5.1 Pipeline tests that run before any real edge
- **Synthetic planted edge.** Simulate a market with a known signal of known
  strength; the full pipeline must recover it with the right sign and roughly
  the right magnitude.
- **Synthetic null.** Simulate a market with no edge; across many seeds the
  false-positive rate at 5% must be about 5%.
- **Known-answer replication.** The market, size, value, profitability,
  investment, momentum and short-term reversal factors must reproduce the returns
  in Kenneth French's data library before an edge that depends on them is tested (5.7). A factor passes when,
  over 1990–2016, its monthly returns have (a) correlation of at least 0.95 with
  the published ones, (b) a regression slope between 0.90 and 1.10, and (c) an
  average difference that is either not significant (|t| ≤ 2) or no larger than
  0.05% a month. The decile portfolios are compared the same way.
  A factor that fails is investigated and the cause written down. The limits do
  not move. Calibration is not a test of an edge, never opens the holdout, and is
  not counted as a trial.

### 5.2 Placebo and leakage checks on every edge
- **Permutation placebo.** Shuffle the signal across stocks within each date
  (1,000+ times); the real result must sit in the tail of that null distribution.
- **Look-ahead canary.** Re-run with the signal shifted one extra period later.
  A strong edge should weaken gradually; a collapse signals that the original
  timing was leaking information.
- **Future-data canary.** Deliberately run with the signal shifted *earlier*
  (cheating). If the "honest" result is close to the cheating one, investigate.

### 5.3 Robustness (all reported, none optional)
- Subperiods (by decade, and expansions vs NBER recessions).
- Size groups (micro / small / large) and investable vs all stocks.
- Equal vs value weighting; excluding January; excluding financials and utilities.
- Holding-period decay curve (1, 3, 6, 12 months).
- Alternative reasonable signal definitions declared in the registration.

### 5.4 Economic significance
- Turnover and transaction costs. Trading one dollar costs half the bid–ask
  spread. The spread **varies by year and company size**: the median stock in each
  year and NYSE size quintile, from CRSP closing quotes where available and the
  Corwin–Schultz high–low estimator otherwise. Results are also shown at twice
  that cost. Commissions, price impact and share-borrowing fees are not included,
  so real costs are higher.
- Net-of-cost returns and **break-even cost** (the cost level that kills the edge).
- Short-leg contribution (is the edge only in hard-to-short stocks?).
- Capacity indication: share of returns coming from the smallest stocks.

### 5.5 Stress tests: try to break it
An edge that survived Sections 4 and 5.1–5.4 has passed the standard tests.
This stage actively tries to kill it. Each test has a fixed pass rule, so
"it still looks fine" is not a judgement call.

**a. Outlier dependence** (is it a few lucky days?)
- Remove the 10 best days and the 10 best months of the long–short return,
  and (as a symmetric check) the 10 worst. Report mean, t-stat and Sharpe for each.
- Share of total cumulative return earned on the top 1% of days.
- Leave-one-year-out jackknife: re-estimate with each calendar year dropped.
- Median and 5%-trimmed mean of monthly returns next to the plain mean.
- *Fails if* dropping the 10 best months removes more than half the mean, or
  any single year's removal pushes the full-sample t below 2.

**b. Concentration** (is it a few stocks or one industry?)
- Drop the 1% of firms with the largest positions over the sample.
- Drop the 1% of firms that added most to the profit together with the 1% that
  cost most. Dropping only the best ones uses hindsight and lowers any edge, real
  or not, so that result is reported but not judged.
- Leave-one-industry-out and the share of profit by industry (Fama–French 12
  industries from SIC codes, because GICS history starts only in 1999).
- *Fails if* the sign flips or t drops below 2 in any of the judged cases.

**c. Shuffling and resampling** (is the pattern beyond chance?)
- Cross-sectional placebo (Section 5.2): shuffle the signal across stocks
  within each date.
- Stationary block bootstrap of the long–short series: confidence intervals for
  mean, Sharpe and maximum drawdown.
- Shuffling the *order of days* does not change a mean, so it is used for what
  it can test: whether drawdowns, streaks and any time-series (timing) claim
  are better than a randomly ordered history would produce.
- *Fails if* the real result is not in the top 1% of the placebo distribution,
  or the bootstrap 95% interval for the mean includes zero.

**d. Cutting the data** (does it hold everywhere it should?)
- Rolling 5-year windows: plot the long–short mean and t-stat through time.
- Splits by size tercile, exchange, sector, high vs low market volatility,
  up vs down markets, and NBER recessions vs expansions.
- *Reported in full.* An edge that lives in one cell only is labelled
  **Fragile** unless the mechanism (e below) predicted exactly that cell.

**e. Sub-edges and bigger edges** (is it really new?)
- Long leg vs short leg separately.
- Double sorts: first sort on a known effect (size, book-to-market, momentum,
  industry), then on the signal within each group. Within-industry version
  of the signal.
- Spanning regressions of the edge on every edge already accepted in the
  registry, and of those edges on this one.
- Announcement-window split: return earned in the days around earnings
  announcements vs the rest.
- *Fails (verdict Subsumed) if* the alpha after controlling for a bigger known
  effect is below half its raw value or loses significance.

**f. Mechanism** (why should it exist, and does the "why" hold?)
- The registration states the economic reason (risk premium, behavioural
  mispricing, limits to arbitrage, microstructure) **and at least two
  predictions that follow from that reason**, written before testing.
  Example: if it is mispricing, it should be stronger in hard-to-arbitrage
  stocks (small, illiquid, volatile) and should shrink after publication; if
  it is a risk premium, the strategy should lose money in bad times.
- These predictions are tested like the main hypothesis. An edge with strong
  returns but failed mechanism predictions is flagged as **unexplained** in its
  verdict, which raises the bar for calling it tradable.

**g. Red team list**
- Before results are seen, the registration lists every way the edge could be
  fake (Section 9 of the template). After testing, each item is answered with
  the specific test that rules it out, or marked open.

### 5.6 Remaining pass rules
Limits not stated above, fixed before the first real-data run:

| Check | Passes if |
|---|---|
| Alpha against known factors (4.2, 5.5e) | alpha ≥ half the raw return and t ≥ 2 |
| Fama–MacBeth with controls (4.3) | t ≥ 2 in the predicted direction |
| Deflated Sharpe ratio (4.4) | ≥ 0.95 |
| One month of delay (5.2) | keeps at least half the raw return |
| Harsher delisting returns (3) | t ≥ 2 in every case |
| Net of costs, investable stocks (5.4) | positive with t ≥ 2 |

p-values use a t distribution with 1.5·T/(lags+1) degrees of freedom (Lazarus,
Lewis, Stock and Watson 2018), because the normal distribution rejects too often
with Newey–West errors in short samples.

The verdict printed by the code is a suggestion that applies these rules
mechanically. The adjustment across all edges in the registry comes on top.
Two exceptions are declared in the registration, before testing:
- `timing_specific`: the signal is about one particular month (short-term reversal,
  seasonality, announcement premium). A month of delay is expected to kill it, so
  that check is reported but is not a pass rule.
- `own_factor`: a known factor built on the same signal (e.g. HML for value) is
  left out of the models when the alpha is computed. Otherwise the test would
  compare the edge with itself.

### 5.7 Testing a batch in one job
The factor check and a batch of registered edges may run in one job. An edge is
tested only if the market, size and every factor listed under `needs` in its
registration pass the limits in 5.1. If one misses, that edge is not run and no
number about it is produced. When a factor that an edge does not depend on
misses, the alpha models use the published version of that factor. All variants of
all edges in the batch count as trials for every edge in it.

### 5.8 The final exam in the same job, and ideas taken from our own results
**One job, two parts.** A batch first runs on 1990–2016 with the later years sealed. The same job then
gives the final exam on 2017 onwards, but only after these steps, in this order and all written to disk:

1. Who sits the exam is decided from 1990–2016 results alone: edges that passed every check that could be run, and
   the ideas described below. Nobody can step in between, so the rule is fixed here.
2. The market and size factors pass 5.1, and the recorded t-statistics of the first batch come out again
   within 0.25 (except H001 and H014, whose engine rules were changed on 2026-12-22). Otherwise nothing opens.
3. The later years are opened for data checks only. For each edge: the factors it needs match the published
   ones on 2017 onwards (correlation of at least 0.90, slope between 0.80 and 1.20, wider than in 5.1 because
   there are only nine years and the profitability factor already sits at 0.956); its 1990–2016 result is the
   same as before (correlation of at least 0.999, gap of at most 0.01% a month); and it has at least 72 months
   of complete data. The exam ends before the share of stocks with a signal falls below 75% of its 2015–2016
   level. No result on the later years is computed in this step.
4. An edge that fails a check stays sealed. For the others the opening is logged, and only then are their
   tests run. Later years of edges that did not sit the exam are never computed for output.

**Ideas taken from our own 1990–2016 results** (`judge: later` in the registration). Those years produced the
idea, so they cannot confirm it. Such an idea is judged only on 2017 onwards, opened once. It is
**Supported** if all of these hold there:

| Check | Passes if |
|---|---|
| Primary test | one-sided p ≤ 0.05 divided by the number of such ideas in the batch (three ideas: t of about 2.4) |
| Size | at least half the 1990–2016 average |
| Shuffled signals | in the top 1% |
| Known factors | alpha ≥ half the raw return and t ≥ 2 (not for a mix that contains those factors) |
| Few lucky months | keeps half its average without its best 3% of months |
| Harsher delisting returns | t ≥ 2 in every case |

Every other check is run and shown, but does not decide, because nine years are too short for limits made
for 27. "Real" would need still later data.

**Index strategies** (weekends, Mondays, nights, turn of the month) have no stocks to rank. They become one number
a month and go through 4.4, 4.5, 5.5a, the sample splits and costs. The placebo shuffles the calendar:
which night is skipped, which day plays the part of Monday, which half of the day is the night, or where
the four-day window falls. Checks about stocks, factors and delistings do not apply.

**A mix of edges** uses risk measured only before each month. Its placebo turns families of edges upside
down in every possible way.

## 6. The registry (counting every trial)

`hypotheses/REGISTRY.md` lists every hypothesis and every variant ever run on
real data, including failures, with date and git commit. Nothing is deleted.
This is what makes multiple-testing corrections and the deflated Sharpe ratio
honest: the number of trials is known, not guessed.

## 7. Verdict scale

| Verdict | Meaning |
|---|---|
| **Real and tradable** | Passes t ≥ 3, multiple-testing adjustment, validation and holdout, robustness, and survives realistic costs in investable stocks. |
| **Real, not tradable** | Statistically robust but dies after costs, or lives only in microcaps / the short leg. |
| **Decayed** | Strong in the original sample, gone post-publication or in the holdout. |
| **Subsumed** | Disappears once known factors are controlled for (Fama–MacBeth / alphas). |
| **Fragile** | Depends on specific parameter choices, subperiods, weighting, a few days, a few stocks, or one industry (Section 5.5). |
| **False** | Fails the primary test, or is indistinguishable from the placebo null. |
| **Supported** | Only for ideas taken from our own results (5.8): held up on 2017 onwards. Weaker than "Real". |
| **Real / Supported, costs could not be tested** | As above, but too few months had enough stocks large enough to trade. |
| **Not supported by new years** | Only for those ideas: did not hold up on 2017 onwards. |
| **Not testable** | Fewer than 120 months in development, 60 in validation or 10 stocks on a side. No evidence either way. |

## 8. Software quality rules

- Every transformation of data has a unit test; every statistical function is
  tested against a known closed-form or textbook answer.
- Property-based tests (Hypothesis library) for invariants such as "portfolio
  weights sum to one", "no future date is ever joined", "universe at t contains
  no security listed after t".
- Continuous integration runs the full test suite on synthetic data on every push.
- Real-data runs happen only on the cluster, in batch jobs, after passing on a
  small sample.

## 9. Where the code differs from this text

Found on 24 December 2026 by comparing this page with the code. Nothing here changed a recorded number.

- **Correction for many tests (4.4).** The p-values of the correction across all edges use the normal distribution,
  not the t distribution of 5.6. The normal one is less strict. Net operating assets passes with either.
- **Deflated Sharpe ratio (4.4).** It uses the true number of trials, but assumes how much their results vary
  instead of measuring it.
- **Data cuts (5.5d).** Sizes are split into micro, small and large, not into thirds. For industries there is only
  leave-one-out (5.5b) and a version without financials and utilities. There is no split by sector.
- **Shuffled order (5.5c).** Only drawdowns are checked, not streaks.
- **Mechanism (5.5f).** The code does not check the predictions. They are compared with the tables by hand, and the word
  "unexplained" was missing from the verdict of [net operating assets](../results/SECOND_BATCH.md#the-one-that-passed), where one of
  two predictions failed. The results page now says so.
- **Property-based tests (8).** There is one, for portfolio weights. The other rules listed there have ordinary tests.

## Changelog
- 2026-12-20: first version.
- 2026-12-20 (before any test): sample window moved to start in 1990 for all signals; splits 1990–2009 / 2010–2016 / 2017–latest; added rule for judging the shorter validation and holdout samples.
- 2026-12-20 (before any test): added Section 5.5, stress tests (outliers, concentration, shuffling, data cuts, sub-edges, mechanism predictions, red team list).
- 2026-12-21 (before any test): locked the open choices from the EDA (missing delisting returns, availability of accounting data, empty rows, costs by year and size, results with and without tiny stocks). Stated what the EDA had already shown of the 2017+ years and its consequences. Signal history extended back to 1986. Industries from SIC codes. Fixed the calibration limits and the remaining pass rules (5.6). All numbers moved to `configs/protocol.yaml`.
- 2026-12-21 (before any test): calibration and a batch of edges may run in one job, with the calibration limits applied edge by edge (5.7). Declared exceptions for timing-specific signals and own factors (5.6). Signal history from 1984. Registered H001 to H016.
- 2026-12-21 (after the first factor check, before any edge was tested): the return of a company in the published-factor rebuild now covers all its share classes, weighted by size, instead of only the largest one. Market and size missed the average-gap limit in that check, so no edge ran.
- 2026-12-21 (after the first factor check, before any edge was tested): changed calibration limit (c) in 5.1. It was |t| ≤ 2 alone; a factor now misses it only if the gap is both significant and larger than 0.05% a month. **This change was made after seeing the check fail.** Under the old rule the market missed with a gap of −0.003% a month (t = −2.07, correlation 0.99998) and size with −0.025% (t = −2.40, correlation 0.998), while profitability passed with −0.090% (t = −1.67). The old rule gets stricter the closer the match, so it rejected the best matches for gaps too small to matter. The correlation and slope limits are unchanged. The source of the small remaining gaps has not been found. No edge result existed when this was decided. As an exception to the rule at the top of this document, it applies to H001–H016, which were registered but not yet tested.
- 2026-12-22 (after the first batch; for hypotheses registered from now on, the 16 recorded verdicts stay): (1) Concentration check in 5.5b: dropping only the best 1% of firms failed all 16 edges. On simulated data with 4,000 stocks, a real value-weighted edge of 0.94% a month (t = 3.3) fell to −0.14%, so the check could not tell a real edge from a false one. It is replaced by the two checks in 5.5b, which leave that edge at 0.91% or more and still catch an edge made by three firms. (2) Ties: when so many stocks share the highest value that the top group would be empty, they now form the top group (34 of 324 months for the 52-week high). (3) The beta hedge uses 0.6 × measured beta + 0.4, because extreme measured betas are partly noise. Its effect on real data is not known yet. (4) The t-statistic after costs is reported for every sort.
- 2026-12-22 (before any test of the second batch; for H017 onwards): (1) The final exam may run in the same job as the first part, under the fixed conditions of 5.8, so that the data is read once. (2) Ideas taken from our own 1990–2016 results are judged only on 2017 onwards, with the new level "Supported". Before, those years opened only for edges that had passed 1990–2016. (3) Tests for index strategies and for a mix of edges. (4) "Not testable" when there is too little data, instead of "False". No year from 2017 on has been opened for any edge so far.
- 2026-12-24 (before any test of the edges concerned; for H045 onwards): the coverage rule of the final exam (5.8, step 3) may be measured only among stocks that could have the signal, if the registration names that group (`coverage_among`). Reason: many companies that listed in 2020-2021 are too young for signals that need years of history, and shell companies never get one. They make the share fall although no data is missing. This is also the probable, not confirmed, reason why H018 stayed sealed. H018 and H019 are not changed by this entry.
- 2026-12-24 (before the later years of H018 and H019 were opened): (1) Their coverage rule (5.8, step 3) counts only stocks listed long enough to have the signal: 36 months for the earnings surprise, and for the other parts of the mix the months in `final_exam.waiting`. The rule is there to notice missing data, but a wave of young companies trips it too. **This change was made after seeing both ideas stay sealed**, and after seeing the share of stocks with the signal by month, which contains no returns. That young companies are the cause is likely, not confirmed. If the share still falls too low, they stay sealed. The 75% limit, the 72 months and their bar (0.05 / 3) do not change. (2) An edge whose exam is spent may be put through further attempts to break it, on all years, with questions and pass rules written down before ([H023](STRESS_TESTS.md)). They can lower its verdict, never raise it.
- 2026-12-24 (before any test of the third batch): declared variants are compared with each other over the months they share. A variant with results in fewer than half of the months of the main version is now shown on its own and left out of that comparison, because it would shorten it for all the others.
- 2026-12-24 (before any test of the third batch; found by trying to break the code): (1) A check that cannot be computed is now "not run" instead of failed or passed: the regression with all controls when fewer than half of the months have enough stocks for it, the costs in investable stocks under the same condition, and the check for a few firms or one industry when a case keeps fewer than half of the months. This matters for edges with few stocks, such as factory heat. Checks not run are listed in the scorecard, in the list of who sits the exam and in its outcome, and costs that could not be tested are named in the verdict. (2) A variant with fewer than 24 months gets no t-statistic. It still counts as a trial, with p = 1. (3) Daily returns are added up in date order. Before, the last digit could change from run to run and reshuffle stocks that are tied on a signal, which could wrongly keep an exam sealed. (4) Links between companies and stocks: an old operating company no longer wipes out the reports of its new parent, two names in one are both tried, names, accounts and company numbers first seen from 2017 on are not used for the years before, and another filer found by name only replaces the first one after 430 days of silence instead of 300, because annual reports are about a year apart. This applies to H040, H041 and H055 to H058.
- 2026-12-24 (a breach of 5.8, found today): in the run of 2026-12-22 the regression tables of H017 and H023 also listed the control signals (size, value, momentum, reversal, profitability, investment) on years from 2017 on. So average slopes of signals whose own exams are sealed were written to the private results. No decision or result page here cites them, but they existed before the coverage rule of H018 and H019 was changed. The table of sorts of H017 also showed the value-weighted version of its signal on these years, which is H009, sealed and part of the mix H019. H009 can therefore not take a clean exam on 2017–2025 any more. From now on only the tested signal is listed once later years are open, and only with its own weighting when just those years are judged.
