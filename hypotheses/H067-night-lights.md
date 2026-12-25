# H067: Light at the factories at night, seen from space

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-25
**Status:** registered, not run

## 1. Hypothesis
Companies whose factories got brighter at night over the last calendar year, compared with the area around them, earn more over the following
year than companies whose factories got darker.

## 1b. Mechanism and its predictions
A factory that adds a shift, a hall or a car park shines more. Satellites see it every clear night, the accounts show it later and
mixed with prices and acquisitions. If investors do not watch the lights, the stock follows late.

1. The gap is larger in small companies, which fewer people follow (variant 1).
2. Most of the gap comes in the first six months after 31 March, before the accounts have told the same story (table: holding_period).

## 2. Source
The measurement is our own. Light at night follows economic growth of countries and regions: Henderson, Storeygard and Weil (2012), *Measuring
Economic Growth from Outer Space*. We know of no published test with the factories of listed American companies, so there is no size to
compare with.

## 3. Signal definition
`night_lights`: average over a company's factories of the growth of log(1 + light) within 1.5 km, minus the growth of the ring between
5 and 25 km around it, divided by the spread over all factories of that year, clipped at 4, minus the average factory.

**Two satellites, never mixed.** DMSP (yearly pictures) gives the growth of 1993 to 2013, VIIRS (monthly pictures) that of 2014 on. Growth is always one
series against itself: DMSP year on year, VIIRS the middle value of at least six months, each against the same month a year earlier.

**Factories and owners.** 58,192 factories from the EPA list that reported in at least two years. The owner is that of 31 December, rebuilt from filings of
the time (`owners_listed.csv`, as in H042).

**Timing.** The growth of a year counts from 31 March of the next, for at most 400 days. First value: March 1994.

**Does it measure anything?** The rule was written first, half of the map or of the companies was used to design, and the other half was looked at once.
No stock price was used.

| Check, unseen half | Cases | t | Limit |
|---|---:|---:|---:|
| Output that the same factory reports to the EPA for the same year | 175,382 factory-years | **5.8** | 3 |
| Sales in the owner's accounts, same year, 2009 to 2025 | 451 companies | **2.06** | 2 |

The second pass is thin. Calculated afterwards, on both halves together (2009 to 2024) unless stated otherwise:
- The unseen half without 2025, which had only six months of pictures: t = 1.87, below the limit.
- All companies: t = 2.9, and 2.05 if the errors are grouped by year. Without 2020 and 2021: t = 1.6.
- The new satellite (2014 on): t = 3.2. **The old one (2009 to 2013): t = −0.3.**
- Sales of the following year: t = 1.3.

Code: `scripts/lights/`, `src/edgetest/company_values.py`. The stock is found by `src/edgetest/company_links.py`.

## 4. Portfolio construction
5 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day after the signal. Fifths, because only
350 to 690 companies a year have a value.

## 4b. Specification read by the code
```yaml
edge: City lights at night
signal: night_lights
direction: 1
n_bins: 5
weighting: vw
universe: all
min_leg: 10
coverage: night_lights
coverage_among: night_lights_known
variants:
  - {label: every stock equal, weighting: ew}
  - {label: documented owners only, signal: night_lights_documented}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(up to 2009) and in the full sample.

## 6. Declared variants
1. `every stock equal`: the same groups, equal-weighted.
2. `documented owners only`: without owners that were filled in with the help of later filings or are marked as uncertain.

Investable stocks are reported for every edge, but never decide.

## 7. Power
Low, and lowest where it matters. Development (1994 to 2009) and most of 2010 to 2016 rest on the old satellite, which is noisy: in 2013, when both
flew, their growth at the same factories correlates at only 0.35. The good satellite covers the locked years, and those open only if the
early years pass. So a miss is likely even if the idea is right, and will be read as "not shown", not as "shown to be zero".

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable, which is no evidence either way.

## 9. Red team list
- **The neighbour shines, not the factory.** 1.5 km around a factory includes other sites, and the old satellite blurs light over several kilometres.
- **New lamps, not more work.** Cities changed to LED lamps, which the new satellite partly does not see. The ring around the site takes out what the whole area does.
- **Snow, fires and gas flares** add light. The middle of the months, not their average, is used with the new satellite.
- **Bright city centres are missing until 2013.** The old satellite stops counting at 63. The makers of the file repaired such points with pictures of
  other years, later ones included, so points of 45 or more in either year are left out. A repaired point could still
  end up below 45 when stray light is subtracted. About 30% of the factories are left in a typical year.
- **Edited afterwards.** The old series was put on one scale in 2022, with fixed factors per year for the whole world. That does not change who grew more than whom in a
  year by much, but nobody had this file at the time. Part of the new series was reprocessed in 2023.
- **Could it have been traded?** 31 March is a guess at when a year of pictures could have been ready. Some monthly files of 2024 reached the public archive we used only in August 2025.
- **Owners rebuilt afterwards.** Answered by variant 2. In the 1990s only about half of the listed plants were found.
- **Factories chosen afterwards.** A factory must have reported in at least two years between 1987 and 2025.

## Notes
- No return of this signal was known when this was written. The results of H040 and H042, two other signals from the same factories, were: both False.
- **H068 was dropped before registration:** the light of the wider area, 5 to 25 km around the factories. The light of whole counties follows their employment
  (unseen half: t = 3.9), but the area light of a company's factories does not follow its sales (t = −1.4 and 0.3).

## Amendments
- (none)
