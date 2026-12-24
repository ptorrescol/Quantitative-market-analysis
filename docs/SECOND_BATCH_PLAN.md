# Plan of the second batch: 20 ideas

> **Tested on 22 December 2026: [see the results](../results/SECOND_BATCH.md).** This page is the plan as it
> was written before the run. Each idea has its own file with the exact rules. Click an idea to read it. Ideas 1 to 20 are H017 to H036.

Last updated: 22 December 2026.

## The 20 ideas

The group decides [how an idea is judged](#how-each-group-is-judged).

| # | Idea | What we expect | Group |
|---|---|---|---|
| | **Follow-ups from the first batch** | | |
| 1 | [Net share issuance, every stock counted equally](../hypotheses/H017-net-share-issuance-equal-weight.md) | companies buying back shares beat those issuing them | A |
| 2 | [Post-earnings drift, every stock counted equally](../hypotheses/H018-earnings-drift-equal-weight.md) | prices keep moving in the direction of an earnings surprise | A |
| 3 | [One edge made of all 16](../hypotheses/H019-combined-edge.md) | the mix is steadier than its parts | A |
| | **The Nasdaq** | | |
| 4 | [Monday's open to Friday's close](../hypotheses/H020-nasdaq-week-without-weekend.md) | skipping weekends beats holding all the time | C |
| 5 | [Monday's open to Monday's close](../hypotheses/H021-nasdaq-monday.md) | Mondays beat the other days | C |
| 6 | [Close to next open](../hypotheses/H022-nasdaq-night.md) | the gains come at night, not during the day | B |
| | **Company accounts** | | |
| 7 | [Net operating assets](../hypotheses/H023-net-operating-assets.md) | companies whose balance sheet has swollen do worse | B |
| 8 | [Cash profitability](../hypotheses/H024-cash-profitability.md) | companies earning more in cash do better | B |
| 9 | [Research spending](../hypotheses/H025-research-spending.md) | high research spending for the company's price pays off | B |
| 10 | [Improving companies (F-score)](../hypotheses/H026-improving-companies.md) | cheap companies with improving accounts beat cheap ones getting worse | B |
| 11 | [Risk of failure](../hypotheses/H027-failure-risk.md) | companies close to failing do worse, not better | B |
| | **Prices and trading** | | |
| 12 | [Hard-to-trade stocks](../hypotheses/H028-illiquidity.md) | investors are paid for holding them | B |
| 13 | [Unusual trading volume](../hypotheses/H029-unusual-volume.md) | stocks with a sudden jump in volume do better next month | B |
| 14 | [Long-term reversal](../hypotheses/H030-long-term-reversal.md) | the losers of the last few years beat the winners | B |
| 15 | [Industry leaders](../hypotheses/H031-industry-leaders.md) | small companies follow the big ones in their industry with a delay | B |
| | **Events and dates** | | |
| 16 | [Dividend month](../hypotheses/H032-dividend-month.md) | stocks do better in months when a dividend is due | B |
| 17 | [Stock splits](../hypotheses/H033-stock-splits.md) | companies that split their shares keep doing well | B |
| 18 | [New listings](../hypotheses/H034-new-listings.md) | recently listed companies do worse | B |
| 19 | [Turn of the month](../hypotheses/H035-turn-of-the-month.md) | the last day and first three days of a month earn most of the return | C |
| 20 | [S&P 500 changes](../hypotheses/H036-sp500-changes.md) | added stocks lag and removed stocks recover | C |

Every idea can be tested with prices, volumes, dividends, index membership and quarterly
accounts. Ideas that need analyst forecasts, options or intraday prices were left out because
we do not have that data.

## What 20 ideas do to the bar

**The more we test, the more lucky winners we get.** If all 20 ideas were worthless and
unrelated, the chance that at least one still looked good would be:

| Bar | Chance of at least one lucky winner in 20 |
|---|---:|
| t above 2, the usual bar | 37% |
| t above 3, our bar | 3% |

So the bar stays at t ≥ 3, and on top of it comes the correction for everything tested so far.
With the 36 tests already run and 23 new ones (20 ideas, and a second version of the three Nasdaq
ideas), the best result needs a t of about 3.3 to survive the strictest version of that
correction. It would have been about 3.2 after the first batch.

## How each group is judged

**Group A: ideas that came from our own results.** They were chosen because of what we saw in
[1990–2016](../results/FIRST_BATCH.md), so those years cannot confirm them. The fair test is 2017
onwards, opened once. With three ideas in this group, each needs a t of about 2.4 on those
years. The best verdict is "Supported", a new level: it held up on new years, but they
are too few to call it real. The [protocol](TESTING_PROTOCOL.md) was changed for this, with a
date and a reason, before anything ran.

**Group B: ideas new to this project.** We have not looked at how any of them did in our data.
They follow the normal path: 1990–2009, then 2010–2016, and 2017 onwards only if they pass.
They can earn any verdict. Almost all come from published research, which tends to report what
worked, so we expect many to be weaker than published.

**Group C: ideas whose later years we have partly seen.** Before the rules were written, we
looked at average returns by weekday, around the turn of the month, and around S&P 500 changes,
in all years. So 2017 onwards is not a clean exam. The
[protocol](TESTING_PROTOCOL.md#2-sample-splits) says these must also hold on data from January
2026 onwards. That is less than a year so far, so a good result would stay open for a while. A
failure can be called now.

## Follow-ups from the first batch

### 1. Net share issuance, with every stock counted equally
- **Test:** buy the tenth of companies that reduced their shares most over 12 months and sell
  the tenth that issued most. All stocks count equally, so small ones dominate.
- **Why:** in 1990–2016 this version earned 1.06% a month (t = 3.73), and part of it survived
  costs.
- **Main doubt:** small stocks are expensive to trade and hard to sell short. A second version
  uses only stocks large enough to trade.

### 2. Post-earnings drift, with every stock counted equally
- **Test:** buy the tenth of companies with the best earnings surprises and sell the tenth with
  the worst.
- **Why:** in 1990–2016 this version earned 1.19% a month (t = 5.62), but costs took almost all
  of it.
- **Main doubt:** the outcome is partly known already. Published work finds the drift
  [gone in large stocks since 2006 and recently in the smallest ones too](https://nowpublishers.com/article/Details/CFR-0122).

### 3. One combined edge
Risks that are unrelated partly cancel out, so a mix can be steadier than its parts. This only
works if the parts are real: mixing noise gives noise.

- **Members:** all 16 edges, each in the direction first predicted, including the ones that
  lost money. Keeping only the winners would make the past look good by construction.
- **Weights:** equal risk for each of ten families, then equal risk inside a family. This stops
  near-copies from counting twice. Risk is measured only with the 36 months before each month.
- **Judged:** after costs, in stocks large enough to trade.
- **To keep the years from 2017 clean,** the run will report only the mix, not its 16 parts.

| Family | Edges |
|---|---|
| Value | value |
| Momentum | momentum, 52-week high, industry momentum |
| Reversal | short-term reversal |
| Size | size |
| Low beta | low beta |
| Quality | gross profitability, accruals |
| Growth and issuance | asset growth, net share issuance |
| Earnings news | post-earnings drift, announcement premium |
| Lottery | idiosyncratic volatility, lottery stocks |
| Seasonality | return seasonality |

## The Nasdaq

### 4. Nasdaq: buy on Monday, sell on Friday
- **Assumed reading:** buy at Monday's open and sell at Friday's close, every week. After a
  holiday, use the first and last trading day of the week.
- **Test:** does it beat simply holding the Nasdaq all the time? The market rises on average, so
  almost any way of owning it looks good on its own. The only difference between the two is
  the weekend, from Friday's close to Monday's open. The idea works only if that stretch loses
  money, or earns less than cash, by more than the cost of one round trip a week.
- **What others found:** the "weekend effect" is old and well known. One study finds it
  [disappeared after 1975](https://news.asu.edu/20170201-discoveries-asu-research-debunks-myth-stock-market-weekend-effect),
  another [after 1987](https://www.bostonfed.org/publications/research-department-working-paper/1998/weekends-can-be-rough-revisiting-the-weekend-effect-in-stock-prices.aspx).
  Both looked from close to close, not at the open.

### 5. Nasdaq: buy at Monday's open, sell at Monday's close
- **Test:** is the average return from open to close on Mondays above zero after costs, and
  higher than on the other four days?
- **Main doubt:** one round trip every week for a single day of return, so costs matter a lot.
- **Link with idea 4:** both depend on Monday's opening price. If that price is unreliable, both
  results are.

### 6. Nasdaq: hold it only at night
- **Test:** buy at every close and sell at the next open. Does that beat holding all the time,
  and does it beat holding only during the day?
- **Why:** research finds that overnight and daytime returns
  [behave very differently and that the pattern lasts for years](https://ideas.repec.org/p/ehl/lserod/87481.html).
- **Main doubt:** it trades twice every day, so costs will probably eat it.

## The Nasdaq data
| Need | Do we have it? |
|---|---|
| Nasdaq stocks, daily | Yes. We build the index ourselves: all Nasdaq common stocks, weighted by size |
| Opening prices | Yes, but not for every year. The run finds the first usable year, and the test starts there |
| QQQ, the fund most people would trade | Not checked. The run looks for it and, if it is there, repeats the three Nasdaq tests as a second version |
| The official Nasdaq indexes | Not found in the data so far |

An opening price is one trade per stock and nobody can buy thousands of stocks exactly at it, so
a good result on our index would still have to show up in a fund such as QQQ.

## Company accounts

Accounts are used only after they became public. Unless noted, we buy the best tenth of
companies and sell the worst tenth, with larger companies counting more.

| # | Measure | Source | Main doubt |
|---|---|---|---|
| 7 | operating assets minus operating debts, divided by total assets | [Hirshleifer and others, 2004](https://econpapers.repec.org/RePEc:eee:jaecon:v:38:y:2004:i::p:297-331) | close to accruals and asset growth, already tested |
| 8 | operating profit without accounting accruals, divided by assets | [Ball and others, 2016](https://ideas.repec.org/a/eee/jfinec/v121y2016i1p28-45.html) | may only repeat gross profitability and accruals |
| 9 | research spending over 12 months, divided by market value | [Chan, Lakonishok and Sougiannis, 2001](https://ideas.repec.org/a/bla/jfinan/v56y2001i6p2431-2456.html) | many companies do not report it, and most that do are in a few industries |
| 10 | nine yes-or-no signs of improvement, among cheap companies only | [Piotroski, 2000](https://econpapers.repec.org/RePEc:bla:joares:v:38:y:2000:i::p:1-41) | few companies qualify, mostly small ones |
| 11 | the published formula for the chance of failure | [Campbell, Hilscher and Szilagyi, 2008](https://www.nber.org/papers/w12362) | most of the gain may come from selling short stocks that are hard to borrow |

## Prices and trading

| # | Measure | Source | Main doubt |
|---|---|---|---|
| 12 | price move per dollar traded, averaged over 12 months | [Amihud, 2002](https://www.casact.org/abstract/illiquidity-and-stock-returns-cross-section-and-time-series-effects) | costs are highest exactly in these stocks |
| 13 | volume at the end of the month compared with the stock's own recent past | [Gervais, Kaniel and Mingelgrin, 2001](https://econpapers.repec.org/RePEc:bla:jfinan:v:56:y:2001:i:3:p:877-919) | trades a lot, so costs matter |
| 14 | return from five years ago to one year ago | [De Bondt and Thaler, 1985](https://alphaarchitect.com/2015/01/quantitative-momentum-research-long-term-return-reversal/) | may only repeat value |
| 15 | last month's return of the largest companies in the same industry | [Hou, 2007](https://ideas.repec.org/a/oup/rfinst/v20y2007i4p1113-1138.html) | close to industry momentum, which failed |

## Events and dates

| # | Test | Source | Main doubt |
|---|---|---|---|
| 16 | own stocks expected to pay a dividend this month, judging only from past payments, against other dividend payers | [Hartzmark and Solomon, 2013](https://ideas.repec.org/a/eee/jfinec/v109y2013i3p640-660.html) | trades a lot, so costs matter |
| 17 | own companies for 12 months after a split, against all other stocks | [Ikenberry, Rankine and Stice, 1996](https://ideas.repec.org/a/cup/jfinqa/v31y1996i03p357-375_00.html) | splits have become rare, so recent years have few cases |
| 18 | companies listed in the last three years against all others | [Ritter, 1991](https://ideas.repec.org/a/bla/jfinan/v46y1991i1p3-27.html) | our data shows the first trading day, not whether it was a public offering |
| 19 | the last trading day and the first three of each month against all other days | [McConnell and Xu, 2008](https://ideas.repec.org/a/taf/ufajxx/v64y2008i2p49-64.html) | very well known, and partly seen before |
| 20 | from the day the index changes, removed stocks against added ones | [Greenwood and Sammon, 2025](https://ideas.repec.org/a/bla/jfinan/v80y2025i2p657-698.html), who find the jump on joining has almost gone | we have the date of the change, not of the announcement, so the first jump cannot be tested |

## How it runs
Everything runs in one job. It first tests 1990–2016 with the later years locked. Then it gives the
final exam on 2017 onwards to the ideas that earned it and to group A, but only if the data checks
in the [protocol](TESTING_PROTOCOL.md) pass. Each idea gets that exam once.

- [x] List of 20 ideas
- [x] Rule for ideas that come from earlier results
- [x] New measures, opening prices, Nasdaq index and combined edge, tested on simulated markets
- [x] One registration per idea
- [x] Run
- [x] Publish every result, good or bad
