# H050: Follow the scientists

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** registered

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
  After 2021 the last owner stands.
- A company in year y is every place it owns in y, also in the years before. A lab that is bought or sold is
  therefore no move.
- Staff: people with a paper from the company in y-3 to y-1.
- Joined: at the company in y, with an earlier place of work, and never at the company before.
- Left: in the staff, with papers in y, all of them from elsewhere. Someone without a paper in y is not counted.
- Not counted either: at least five people who go from one place to the same new place in one year, if they are a quarter or
  more of the active people of the old place or of everybody at the new one (where that place is a company). That is a
  reorganisation or a new name.
- Value = (joined - left) / (staff + 5), for companies with a staff of at least 10. Column `scientist_flow`.
- Public date: 30 June of y+1, valid for 396 days. Papers are in the index within weeks, so this is late on purpose.
- The stock number is the one of DISCERN. Where that number no longer trades (General Motors and Kodak after their
  bankruptcies), patents that DISCERN and Kogan et al. (2017) both matched give the new one.
- Script: `scripts/build_scientists.py`. Tests: `tests/test_scientists.py`.

## 4. Portfolio construction
3 groups, value-weighted, all stocks with a value, rebalanced monthly, traded one day after the signal. The value changes once
a year. Thirds, because the signal exists for few companies: 120 to 140 a year in the values used from 1986 to 1990, about 200 in
1995, 280 in 2000 and 510 in 2010. Before matching with prices a third is about 40 to 50 companies in the early nineties, while a fifth would be 25 to 30.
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
- Many "departures" are professors or guests whose next paper names only the university.
- A one-year hole in the affiliation data looks like departures, and better coverage (2002 and 2003) like arrivals. Both hit all companies.

## Notes
Checks on the finished signal, made without any returns:

- 81.5% of the 650,178 DISCERN authors still have the same number in the OpenAlex file of October 2026.
- The people come from one source in all years. Only the owners change from known to carried forward after 2021. With the owners
  frozen in 2015, the ranking of companies in 2016-2021 has a correlation of 0.99 with the full version in the first year and 0.93 in the sixth. By then the
  frozen list has no value for 192 of 684 companies, so after 2021 mainly coverage is lost, less so accuracy.
- The same flows counted from the papers in DISCERN alone have a rank correlation of only about 0.5 with ours (0.6 with at least
  30 scientists). The size of the staff agrees much better (0.86). The signal is noisy, and that works against finding anything.
- Rank correlation of a company's value with its value a year later: 0.40, after three years 0.12.
- 4% to 20% of the values are exactly zero (7% to 10% in most years). Tied values go to the lower group, so in some years after 2005 the top group is smaller than a third.
- Known cases: Lucent loses scientists every year from 2003 to 2006 (-0.16 to -0.21), Kodak from 2003 on, Xerox from 1998 on. Google and
  Meta gain until 2020. Pfizer shows no mass arrival with Pharmacia in 2003 (+0.07) or Wyeth in 2009 (-0.06).
- Cases that come out wrong: AT&T's own labs are counted with Lucent from 1997, because DISCERN gives those papers to Lucent, so AT&T
  has almost no staff then. Lucent's 2002 value is a little positive, in a year with many extra old papers. Agilent still shows
  arrivals (+0.42 in 2001) from its split from Hewlett-Packard, because its people changed address over several years.

## Amendments
- (none)

## Results (filled in after testing)
Not run yet.
