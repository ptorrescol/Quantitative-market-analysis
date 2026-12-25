# Signals built from scratch

> [All results](README.md) · [First batch](FIRST_BATCH.md) · [Second batch](SECOND_BATCH.md) · [Third batch](THIRD_BATCH.md)

Most tests of market edges start from prices and company accounts, which everybody has. For these ideas I made the data
first, from satellite images, patents, scientific papers, weather records and the text of annual reports, or let a model find the signal.

Each one answers two separate questions: **does the measurement work, and does it make money?** For the factories the first
answer is yes. The second one is no for all of them, so far.

| Signal | What I built it from | Does it make money? |
|---|---|---|
| [Factory heat](#factory-heat) | heat images of 1,016 factories since 1990 | too weak |
| [Factory construction](#factory-construction) | summer images of 42,000 factories since 1984 | too weak |
| [Invention map](#the-invention-map) | patents of listed companies | until 2009, before costs |
| [Chart reader](#the-chart-reader) | price charts and 2,000 pattern detectors | until 2009, before costs |
| [Ratio machine](#the-ratio-machine) | 1,872 accounting ratios made by rule | until 2016 |
| [Rewritten reports](#rewritten-annual-reports) | 31 years of annual reports, word by word | too weak |
| [Follow the scientists](#follow-the-scientists) | places of work on scientific papers | too weak |
| [Weather in the accounts](#weather-in-the-accounts) | daily weather of every US county | too weak |
| [Oil tanks](#oil-tanks-a-side-study) | shadows inside 241 oil tanks | side study, not one of the 50 ideas |

Returns below are per month, for buying the best stocks and selling the worst, before costs, with the t-statistic in brackets.
The bar is a t of 3. Exact definitions and all results are in the linked files.

## Factory heat

**The idea.** A blast furnace or a cement kiln at full work is hotter than one at half speed. Satellites have photographed that heat
since the 1980s, while sales are published only after the quarter ends. If few investors look, the price should learn it late.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/heat-from-space-dark.svg">
  <img alt="Four satellite pictures. The steel mill of Burns Harbor in natural colour and in heat, where the furnaces glow yellow. The mill of Granite City at work and with its blast furnaces idle, when two hot spots disappear." src="figures/heat-from-space-light.svg">
</picture>

**What I built**
1. **The factories.** 1,016 American steel mills, refineries, cement, lime and glass plants, from public EPA files.
2. **The heat.** Landsat images from 1990 to 2025. For each one: how much hotter are the furnaces than at the same season of the three years before?
3. **The owners.** The EPA files show today's owner all the way back to 1987, which would let the test see the future.
   So I rebuilt who owned each factory, and when, from documents of the time. That leaves 95,861 heat readings
   for 590 factories of 230 listed companies.

**Does the measurement work? Yes, but it is noisy.** Factories tell the EPA how much their output changed. In 469 factories I had not looked at before, the
heat follows that output, with t = 5.5. When I compare it with the wrong year on purpose, no positive link remains.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/heat-check-dark.svg">
  <img alt="Bar chart of t-statistics. All 469 factories 5.5, steel 3.1, cement 2.9, lime 2.7, glass 2.3, refineries 1.6. Against the wrong year: 0.6, −0.2, −2.0 and −0.6." src="figures/heat-check-light.svg">
</picture>

It also sees three of four known shutdowns of steel mills. But output explains only about 1% of the yearly changes in one factory's heat.
Weather, clouds and the time of the image explain far more.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/steel-mills-dark.svg">
  <img alt="Heat of six steel mills from 2015 to 2021. In Granite City, Ashland and Great Lakes it falls when the furnaces are idle. In Fairfield it does not. Gary and Burns Harbor kept running." src="figures/steel-mills-light.svg">
</picture>

**Does it say anything about sales? Nearly.** One degree more heat goes with 0.62% more sales growth in the same quarter, with the right sign in all five
industries. With t = 2.94 it just misses the bar of 3, so it counts as [not shown](../hypotheses/H041-factory-heat-and-sales.md). I then tried 18 other ways to
measure the heat, judged only by output, and none was better.

**Does it make money? No.** Companies with hot furnaces did not earn more: −0.20% a month (t = −0.83). Only about 50 listed companies a month own such
factories, so a small edge could stay hidden.

[Full test](../hypotheses/H040-factory-heat.md) · [How the heat is measured](../scripts/heat/README.md) · [Code](../scripts/heat/)

## Factory construction

**The idea.** Companies that build a lot tend to disappoint later. The accounts show the spending late and mixed with other things. A satellite sees the building itself.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/construction-dark.svg">
  <img alt="Two satellite pictures of Blue Springs, Mississippi. In 2005 the site is forest. In 2011 a large car factory with white roofs stands there." src="figures/construction-light.svg">
</picture>

**What I built.** Summer images of 42,000 American factories from 1984 to 2025. The code finds ground that was green for years and then stopped being
green, counts the hectares around each factory, and adds them up by owner.

**Does the measurement work? Yes.** Output grows more in the three years after building, across 35,579 factories (t = 17.7). The property and plant in the
owners' accounts grow more too (t = 3.9).

**Does it make money? No.** Builders did not earn less than the others: the gap is −0.13% a month (t = −1.06).

[Full test](../hypotheses/H042-factory-construction.md) · [How building is measured](../scripts/factories/README.md) · [Code](../scripts/factories/)

## The invention map

**The idea.** Companies that patent the same kind of things share their luck. If a company's neighbours in technology rose last month, it should rise this month,
because most investors look at industries and not at patents.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/invention-map-dark.png">
  <img alt="Map of 1,548 listed companies placed by their patents. Medicine companies sit at the top, computing at the bottom right, vehicles and energy on the left. Ford sits next to General Motors, and Merck next to Pfizer." src="figures/invention-map-light.png">
</picture>

**What I built.** A map that links companies by the patents they were granted, redrawn every year with only the patents known by then.

**Does it make money? Until 2009, before costs.** Following the neighbours earned 1.47% a month up to 2009 (t = 3.08) and −0.01% after. A finer map kept a little more, 0.36%, but not
enough. In stocks large enough to trade, costs take all of it.

Full tests: [technology peers](../hypotheses/H045-technology-peers.md), [on a fine map](../hypotheses/H046-technology-peers-fine-map.md),
[in other industries](../hypotheses/H047-technology-peers-other-industries.md), [over a year](../hypotheses/H048-technology-peers-slow.md) · [Code](../scripts/build_patents.py)

## The chart reader

**The idea.** Many traders act on the shape of a price chart. Can a machine learn which shapes come before good months?

**What I built.** 2,000 random pattern detectors that slide over the last 60 days of every stock, and a model that learns every December, from
past years only, which of them mattered.

**Does it make money? Until 2009, before costs.** It had one of the strongest results of all, 0.97% a month (t = 4.68). But that is 1.30% up to 2009 and 0.02% after, and
it lives mostly in small stocks that are expensive to trade.

[Full test](../hypotheses/H060-chart-reader.md) · [Code](../src/edgetest/charts.py)

## The ratio machine

**The idea.** Investors follow a few famous ratios. What if I build all the ratios a simple rule can make, and let the past decide which ones count?

**What I built.** 1,872 ratios from company accounts and a model that weighs them, refitted every year on the past.

**Does it make money? Until 2016.** It passed every check on 1990–2016, with 0.81% a month (t = 4.97). On the locked years 2017–2025 it made
0.43% (t = 1.09), about three quarters of it in 2024 alone, and failed.

[Full test](../hypotheses/H064-ratio-machine.md) · [Code](../src/edgetest/ratios.py)

## Rewritten annual reports

**The idea.** Companies copy last year's report unless something forces a change, and that is more often bad news than good.

**What I built.** A word-by-word comparison of every annual report with the one of the year before, over 31 years. It also separates the company's own words from
standard text, and counts the bad words that slipped in.

**Does it make money? Too weak.** Companies that rewrite did worse by 0.17% a month (t = 0.91). Counting every stock equally it is 0.55% (t = 2.80),
so there may be something among small companies.

Full tests: [rewritten reports](../hypotheses/H055-rewritten-reports.md), [own words](../hypotheses/H056-own-words.md),
[bad words](../hypotheses/H057-bad-words-slipped-in.md), [quiet rewriting](../hypotheses/H058-quiet-rewriting.md) · [Code](../scripts/reports/)

## Follow the scientists

**The idea.** Scientists know how well their employer's projects are going, and some leave when they go badly.

**What I built.** Every scientific paper names the place where its authors work. Following the same author from paper to paper shows which companies scientists
join and which they leave.

**Does it make money? No.** 0.07% a month (t = 0.35), and the sign changes from one decade to the next.

[Full test](../hypotheses/H050-follow-the-scientists.md) · [Code](../scripts/build_scientists.py)

## Weather in the accounts

**The idea.** A cold winter or a wet spring moves the profits of some companies, and the weather is public before the profits are.

**What I built.** Daily weather of every county, matched to past company reports, to learn how each company's profits react.

**Does the measurement work? No.** The weather did not predict profits (t = −0.96), so there was nothing to trade on. The return is −0.28% a
month (t = −2.38), with the wrong sign.

[Full test](../hypotheses/H061-weather-in-the-accounts.md) · [Code](../scripts/build_weather.py)

## Oil tanks: a side study

**This is not one of the 50 ideas.** It was a check of whether the idea is worth a full test, and the answer was no. Its code is not in this repository.

**The idea.** Many oil tanks have a roof that floats on the oil. When the tank empties, the roof sinks and its wall throws a longer shadow inside. So a
satellite could read how much oil there is before the official weekly number comes out.

**What I built.** A shadow reader for 241 tanks in Cushing, Oklahoma, the main oil hub of the US, on 394 days of Sentinel-2 images since 2017. It was
finished before I loaded the official numbers.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="figures/oil-tanks-dark.svg">
  <img alt="Line chart of oil stored at Cushing from 2017 to 2026. The estimate from tank shadows follows the official figure over the years but is often off by several million barrels." src="figures/oil-tanks-light.svg">
</picture>

**Does the measurement work? For the level, not for the week.** The shadows follow the official level well (correlation 0.85), but the change from one week to
the next poorly (0.27), and that is what moves the price.

**Does it make money? No.** Trading on it gives t = 0.8. Even knowing the official national number in advance earned about nothing since April 2024.

## What I take from it

- **Measuring something real is not enough.** The heat follows output and the ground shows building, yet the stock returns show nothing.
- **Check the measurement before the market.** For the factories and the oil I tested against official figures first, without looking at a price.
  That is how I can tell a bad thermometer from a market that already knows.
- **The dates are the hard part.** Who owned a factory in 1995, and which patents were known then, took more care than the images.

The pictures are drawn by [`scripts/make_pictures.py`](../scripts/make_pictures.py). Satellite images: Landsat, courtesy of the U.S. Geological Survey.
