# H050: Follow the scientists

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Companies that scientists are joining earn more in the following year than companies that scientists are leaving.

## 1b. Mechanism and its predictions
Scientists know how well their employer's projects are going, and they vote with their feet. Their papers show where
they work, but nobody on the market counts them.

1. It is stronger where research matters: medicines and technology (tables by industry).
2. Both sides contribute: arrivals are good news and departures are bad news (table: legs).
3. It is slow news, so it lasts up to a year (table: holding_period).

## 2. Source
The way of measuring is our own. The idea is not new:

- Agrawal, Hacamo and Hu (2021), "Information Dispersion across Employees and Stock Returns", *Review of Financial Studies*
  34(10), 4785-4831, use online CVs of ordinary employees of Russell 1000 firms, 1985-2016. Companies that people leave earn less.
  The working-paper version (FMG discussion paper 792) reports a five-factor alpha of 0.415% a month, t = 3.55.
- The same working paper splits employees by job (Table 6, panel B). For **scientists** the monthly alpha is
  0.27% with equal weights (t = 1.79) and 0.16% with value weights (t = 0.92) from 1985, and 0.33% (t = 2.58) and
  0.40% (t = 1.95) from 2005. So scientists have been looked at before, and the evidence from 1985 is weak.
- A working paper on inventors ("Inventor Turnover and Firm Value", page of D. Choi) says that the net inflow of inventors
  goes with higher returns in the next year. We saw only its summary, without numbers.

We found no test that uses the places of work on scientific papers. That is a short search, not proof that there is none.
There is no published sample for this signal, so `published_sample` is left out.

## 3. Signal definition
- People and places: the author file of OpenAlex (CC0, October 2026): each author's places of work and the years they appear
  on papers. Owners: DISCERN 2 (Arora, Belenzon, Cioaca, Sheer, Shin and Shvadron 2024, O-UDA-1.0), which follows
  subsidiaries and takeovers from 1980 to 2021. Its authors vote, year by year, on which listed company owns which place of work.
  After 2021 the last owner stands. An owner that shares no name with the place counts only from the third year in which it wins
  the vote, because a contract lab or a customer can win it once. About 70 links were refused by hand after reading the names (Ebix is not
  the car supplier Delphi, for example), and three ended at the date of a sale. The lists are in the script.
- A company in year y is every place it owns in y, also in the years before. A lab that is bought or sold is
  therefore no move.
- Who belongs to a company: a person counts from the first year in which the company is the only place of work on that year's
  papers. Professors and guests who always sign with a university as well are left out.
- Staff: people who belonged to the company before y, with a paper from it in y-3 to y-1.
- Joined: belongs to the company from y on, and was seen elsewhere before.
- Left: in the staff, and y is the first year with papers since the last one from the company, all of them from elsewhere. So
  everybody leaves once per stay. Someone without a paper in y is not counted.
- Not counted either: at least five people who go from one place to the same new place in one year (y-3 to y), if they are a
  quarter or more of the active people of the old place or of everybody at the new one (where that place is a company). That is a
  reorganisation or a new name.
- Value = (joined - left) / (staff + 5), for companies with a staff of at least 10. Column `scientist_flow`.
- Public date: 30 June of y+1, valid for 396 days. Papers are in the index within weeks, so this is late on purpose.
- The stock number is the one of DISCERN. Where that number no longer trades (General Motors and Kodak after their
  bankruptcies), patents that DISCERN and Kogan et al. (2017) both matched give the new one. Twelve such links were refused after
  reading the owners' names, because they point to a subsidiary or another company (Dell to VMware, Bio-Rad to Sanofi).
- Script: `scripts/build_scientists.py`. Tests: `tests/test_scientists.py`.

## 4. Portfolio construction
3 groups, value-weighted, all stocks with a value, rebalanced monthly, traded one day after the signal. The value changes once
a year. Thirds, because the signal exists for few companies: 106 to 130 a year from 1985 to 1991, 166 in
1995, 225 in 2000 and 400 in 2010. Before matching with prices a third is about 41 companies in 1990, while a fifth would be 25.
This was decided from the counts alone. The engine makes equal groups, so it is thirds and not the top and bottom 30%.
Breakpoints use all these stocks: with so few, limits from the NYSE alone would leave the size of the groups to chance.

## 4b. Specification read by the code
```yaml
edge: Follow the scientists
signal: scientist_flow
direction: 1
n_bins: 3
weighting: vw
universe: all
needs: []
breakpoints: all
min_leg: 10
coverage: size
variants:
  - {label: equal weight, weighting: ew}
  - {label: at least 30 scientists, signal: scientist_flow_30}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Equal weight.
2. Only companies with a staff of at least 30 scientists, where one person moves the value less.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".
Thirds of a few hundred companies are noisy, and the published numbers for scientists are small, so a miss is likely
even if the idea is right.

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable, which is no evidence either way.

## 9. Red team list
- Growing companies hire, so this may be momentum or investment under another name (alphas, double sorts).
- The closing of a lab is in the news before it is in the papers.
- Papers appear a year or more after the work, and the author may have moved long before.
- Coverage leans to old, big research companies. DISCERN holds only US companies that do research and have at least three
  years of accounts in a row, so foreign companies and very young ones are missing. Companies that went public after 2021 are missing too.
- Who is who and who works where was worked out with today's OpenAlex, not the version of the time. That is a mild look into the
  future in the matching, not in the returns. The same holds for the link to stock numbers.
- People with common names can be mixed up, which looks like a move.
- Departures are measured badly. Of 24 extreme values traced to the people after the last correction, about 85% of the arrivals looked
  real but only about half of the departures. The rest were professors who sign with the company once, people who came back the year
  after, and mixed-up names. This is one reader's judgement of about 160 careers. Over all companies, 22% to 34% of the people
  counted as leaving have a paper from the company again within five years. That cannot be known at the time, so it stays in.
- A spin-off can look like arrivals when its people sign with the new name at different times (Alliant Techsystems from Honeywell, 1992).
- People who stop publishing after they leave are never seen, so a closed lab shows up only weakly.
- `coverage: size` means that the 75% coverage rule of the final exam (protocol 5.8) does not watch this signal: too few stocks can
  have it. Companies that listed after 2021 never get a value.
- A one-year hole in the affiliation data looks like departures, and better coverage (2002 and 2003) like arrivals. Both hit all companies.

## Notes
Checks on the finished signal, made without any returns:

- 81.5% of the 650,178 DISCERN authors still have the same number in the OpenAlex file of October 2026.
- An earlier, looser count was replaced before any test. It took guests for staff and counted one departure in up to three years.
  The ranking of companies has a correlation of 0.58 with it, so the definition matters a lot and the signal is noisy.
- With that earlier count, the flows from the papers in DISCERN alone had a rank correlation of only about 0.5 with ours. With owners
  frozen in 2015, the ranking in 2016-2021 had a correlation of 0.99 with the full version in the first year and 0.93 in the sixth.
  Neither check was repeated.
- Rank correlation of a company's value with its value a year later: 0.31, after three years 0.16.
- 10% to 20% of the values are exactly zero. Tied values go to the lower group, so from 2004 on the top group is often smaller than
  the bottom one (2015: 161 against 184). In every year both hold at least 35 companies, before matching with prices.
- The median company gains (0.03 to 0.05 a year), because young people start with a first paper elsewhere. Only the ranking is used.
- Known cases: Google gains strongly (0.66 in 2006, 0.04 in 2025). Pfizer shows no mass arrival with Pharmacia in 2003 (0.14, as in the
  years around it) or Wyeth in 2009 (0.05). Lucent loses people from 2003 to 2006, but only a little (-0.01 to -0.03), Xerox from 2002
  to 2006 (-0.01 to -0.05), and Kodak is close to zero until 2011: their decline hardly shows.
- Cases that come out wrong: AT&T's own labs belong to nobody from 1997 to 2005, because DISCERN gives those papers to Lucent. Agilent
  shows arrivals (0.53 in 2001) from its split from Hewlett-Packard, because its people changed address over several years.

## Amendments
- 2026-12-24, before any run on real data and without looking at any returns: owners corrected. Tracing 24 extreme values back to the
  careers showed places given to the wrong listed company, such as the car supplier Valeo to a small maker of water heaters. A joint
  project of one year was enough to become the "owner". The rule of the third year and the refused links in section 3 are new.
  Of 14,366 values, 1,038 disappeared and 83 are new. 86% of the values in both versions are identical, and the yearly rankings of these
  companies have a correlation of 0.99. A second sample of 24, drawn after the correction, had one more wrong owner (Nokia for AT&T after
  1996), which was corrected too.

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, later years sealed.

- Primary test: 0.07% a month, t = 0.35. Up to 2009: 0.01%, t = 0.03. 2010-2016: 0.24%, t = 1.15.
- Alpha (FF5 + momentum): 0.45%, t = 2.33. After costs, in stocks large enough to trade: 0.05%, t = 0.27.
- Verdict: **False (not shown).** The years from 2017 were not opened.
- The equal-weighted version (t = 0.65) and the one with at least 30 scientists (t = 0.13) show nothing either.
- It changes sign from decade to decade: 0.67% a month in the 1990s, -0.65% in the 2000s and 0.24% in 2010-2016.
- Prediction 2 did not hold: the companies that scientists leave did not do worse than average (-0.05%).
- Predictions 1 and 3 have nothing to hold on to, because there is no gap to explain.
