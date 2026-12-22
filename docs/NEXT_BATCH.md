# The next batch: what we plan to test

> **Planned, not registered and not tested.** Nothing on this page is a result. Each idea gets
> its own file in [`hypotheses/`](../hypotheses/README.md) with exact rules before it runs, and
> details can still change until then.

Last updated: 22 December 2026.

| # | Idea | In one line | Best possible verdict for now |
|---|---|---|---|
| 1 | [Net share issuance, small stocks](#1-net-share-issuance-with-every-stock-counted-equally) | Companies that buy back shares beat companies that issue them | Supported |
| 2 | [Post-earnings drift, small stocks](#2-post-earnings-drift-with-every-stock-counted-equally) | Prices keep moving in the direction of an earnings surprise | Supported |
| 3 | [One edge made of all 16](#3-one-combined-edge) | Many weak edges together may be steadier than any one of them | Supported |
| 4 | [Nasdaq, Monday to Friday](#4-nasdaq-buy-on-monday-sell-on-friday) | Own the Nasdaq during the week and skip the weekend | Open until there is enough data from 2026 on |
| 5 | [Nasdaq, Monday only](#5-nasdaq-buy-at-mondays-open-sell-at-mondays-close) | Buy at Monday's open, sell at Monday's close | Open until there is enough data from 2026 on |

"Supported" would be a new level: the idea held up on years that were not used to find it, but
those years are too few to call it real.

## How ideas 1 to 3 are judged
They come from the [results on 1990–2016](../results/README.md), so those years cannot confirm
them. The fair test is 2017 onwards, opened once. Today the protocol opens those years only
for edges that first pass on 1990–2016, so this needs a dated rule change before anything is
registered. The bar will allow for the number of ideas tested together.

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

## How ideas 4 and 5 are judged
These are calendar patterns. Before the rules were written, we had already looked at average
returns by weekday for the whole US market, in all years. It was not the Nasdaq and not split
into open and close, but it is close enough that 2017 onwards is not a clean exam. The
[protocol](TESTING_PROTOCOL.md#2-sample-splits) therefore says a calendar edge must also hold
on data from January 2026 onwards. That is less than a year of data so far, so the answer
will probably stay open for a while. A failure in the earlier years can be called now.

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

### The Nasdaq data
| Need | Do we have it? |
|---|---|
| Nasdaq stocks, daily | Yes. We build the index ourselves: all Nasdaq common stocks, weighted by size |
| Opening prices | Yes, but not for every year. The run finds the first usable year, and the test starts there |
| QQQ, the fund most people would trade | Not checked. The run looks for it and, if it is there, repeats both tests as a second version |
| The official Nasdaq indexes | Not found in the data so far |

An opening price is one trade per stock and nobody can buy thousands of stocks exactly at it, so
a good result on our index would still have to show up in a fund such as QQQ.

## Before anything runs
- [ ] Agree the final list
- [ ] Confirm the reading of idea 4
- [ ] Add the rule for ideas that come from earlier results to the protocol
- [ ] Add opening prices, the Nasdaq index and the combined edge to the engine, and test them on
      simulated data
- [ ] Commit one registration per idea

All ideas run together in one job.
