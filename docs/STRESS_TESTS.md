# Trying to break net operating assets

> **Run on 25 December 2026: [it broke on the first question](../results/THIRD_BATCH.md#the-attack-on-net-operating-assets) and
> survived the other tests. Verdict: Fragile.** This page was written on 24 December, before the run. The questions, the assumed costs and the pass rules are
> fixed here and in [`configs/protocol.yaml`](../configs/protocol.yaml) (`stress`).

[Net operating assets](../hypotheses/H023-net-operating-assets.md) passed every check, and its 2017–2025 exam
is spent. So these tests **cannot make the result stronger**. They can only show where it fails. They are
checks of one edge, not new ideas, and are not counted as trials.

## The five questions

| Question | How it is tested | It is broken if |
|---|---|---|
| Is it only a bet on technology companies? | rank companies inside their own industry; leave technology out | either version misses rule A |
| Do missing debt figures create it? | leave out companies without both debt items; then without all four balance-sheet items | either version misses rule A |
| Is it gone after real costs? | spread, commission, price impact and borrowing fee, in stocks large enough to trade, 100 million dollars on each side | it misses rule B |
| Does it need short selling? | the buying side minus the market, after its own costs | it misses rule B |
| How much money fits in it? | the third test for 10 million to 10 billion dollars on each side | reported only |

- **Rule A:** t ≥ 2 over 1990–latest, and in 2017–latest at least half of what the registered version earns there.
- **Rule B:** positive with t ≥ 2 over 1990–latest, and positive in 2017–latest.

**What a failure means for the verdict.** Industry or missing debt: "Fragile". Costs: "Real, not tradable".
Short selling: the verdict stays, with the limit written next to it. If the registered version does not give its
recorded t-statistic again (within 0.25), no answer counts.

**What can already be worked out.** Two of these answers are not open. The version ranked inside industries and the one
without technology were part of the earlier test, for 1990–2016 and for 1990–2025. Together they imply 0.15% and 0.34% a month
for 2017–2025, and rule A asks for 0.49%. So the first question will most likely come out as broken, and the verdict as
"Fragile". The rules were written before anybody did this calculation, and they stay as they are.

**Too little data is no answer.** A version with less than 80% of the months of the registered one, over all years or in
2017–latest, gets "cannot be judged" instead of a pass or a failure. In the versions ranked again or with companies left out, months with fewer than 10 stocks on a side do not count.

## The assumed costs

Our data has no commissions and no borrowing fees, so these are assumptions, taken on the careful side.

| Cost | Assumption | Where it comes from |
|---|---|---|
| Spread | half the median spread of the year and size group | our data, as for every edge |
| Commission per share | 6 cents from 1990, 4 from 2000, 2 from 2010 | about 6 cents in 1993–1998 ([Markets Media](https://marketsmedia.com/flashback-friday-commission-rates)); 0.9 for algorithms and 3.8 through a trader in 2017 ([Nasdaq](https://www.nasdaq.com/articles/see-trading-costs-through-a-new-lens-2019-07-25)). The steps between are ours |
| Price impact | daily volatility × √(order ÷ daily volume), each order done within one day | the square-root law, with a constant of about one ([Tóth and others 2011](https://arxiv.org/abs/1105.1694)) |
| Borrowing fee a year | 5%, 1.5%, 0.5%, 0.35% and 0.3% from the smallest to the largest fifth | 0.17% for 91% of loaned stocks and 4.3% for the rest ([D'Avolio 2002](https://www.aqr.com/insights/research/journal-article/the-market-for-borrowing-stock)); above 2% in 2010 and above 20% in 2025 for the smallest tenth ([NBER conference paper](https://conference.nber.org/conf_papers/f228879.pdf)). The values per fifth are ours |

A harder case is shown next to it, with fees of 20%, 4%, 1.5%, 0.75% and 0.5%, and one with trading costs doubled.
Portfolio sizes are in dollars of December 2016. In other months they are the same share of the market.
