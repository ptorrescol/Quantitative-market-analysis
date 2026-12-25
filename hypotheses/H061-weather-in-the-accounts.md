# H061: Weather in the accounts

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: False (not shown). See the results at the end.

## 1. Hypothesis
Unusual weather moves the profits of some companies in a way that can be learned from their past reports. The
weather of a quarter is public before the profits are. Companies that the weather helped earn more afterwards than
companies it hurt.

## 1b. Mechanism and its predictions
A cold winter or a wet spring is seen by everybody, but what it does to one company's next report takes work to
estimate. Investors who do not do that work are surprised by the report.

1. The edge lives in industries exposed to weather and does not survive without them (tables: cuts, concentration).
2. It is earned largely around the next earnings report (table: earnings_window).
3. It fades when held longer than three months, because by then the quarter has been reported (table: holding_period).

**Read before the returns.** The log shows, in lines that start with `[weather]`, whether the weather predicted
profits at all: the rank correlation between predicted and later reported profit changes, by models that never saw
the reports they predict. It uses no returns. If its t-statistic over the quarters of 1990-2016 is below 2 for
`weather_news`, the weather did not predict profits, and a good return result is labelled unexplained, whatever its
own t-statistic. A t-statistic above 2 is needed for the explanation to stand, but does not prove it.

## 2. Source
The trading rule is ours. We know of no paper that tests it. The idea comes from Addoum, Ng and Ortiz-Bobea (2023),
"Temperature shocks and industry earnings news", Journal of Financial Economics 150(1), 1-45. In 1990-2015, extreme
temperatures moved earnings in 24 of 59 industries, up in some and down in others. Around the temperature events
they find no significant change of analysts' forecasts or prices: abnormal returns of 0.1% to 0.3%, none
significant. That fits a slow reaction, and it fits effects too small to matter just as well. The abstract also says
that forecasts take the temperature into account by the end of the quarter in many industries, which speaks against
this edge. End of the sample and publication month for the before/after comparison: 2015-12 and 2023-10. Everything
before the final exam therefore lies in or just after the period that paper studied.

Prior belief: low. The profit effects are small and the most exposed companies are followed for exactly this reason.

## 3. Signal definition
**Weather.** NOAA nClimGrid-Daily county averages from 1951, weighted by county population: heating and cooling
degree days (base 18.3 C) in the four Census regions, and for the country precipitation, and precipitation on days
with a mean below 0 C as a stand-in for snow. Ten numbers a month. News is the number minus the average of the same
calendar month over the previous 15 years, divided by one fixed spread measured on the years up to 1989. News adds up
over months, so every fiscal quarter gets the sum of its own three months.

**Learning.** Every December, from the statements public at that date (statements from 1984 on):

- Explained: `ibq` minus `ibq` four quarters earlier, over `atq` four quarters earlier, cut at the 5% and 95%
  quantiles of its calendar quarter, minus the median of that quarter.
- By: weather news of the quarter minus weather news of the same quarter a year earlier.
- Ridge regressions in three layers. All companies toward zero, two-digit SIC industries (as known when the report
  came out) toward all companies, companies toward their industry. In the first two layers n companies in a quarter
  count as n / (1 + 0.1 (n - 1)), because they share shocks.
- Penalties: 100, 1000 or 10000 for the first two layers, 30, 300 or 3000 for companies. The pair with the best
  average rank correlation in the predictions of earlier years is used. The first model is of December 1986. The
  models of 1986 to 1988 serve to choose penalties; returns are measured from January 1990.

**Signal.** `weather_news` at the end of month t: the company's coefficients times the weather news of the months
after its last reported fiscal quarter, up to and including t. That is the weather that already happened and is in no
report yet. For a report without a date the rule of the protocol applies (90 or 120 days after the quarter), so weather
that was in fact reported can stay in the signal for some weeks: old news, never early news. Missing if the last reported quarter ended more than 200 days ago, which leaves at most six months.
`weather_sales`: the same, learned from `saleq`.

**When it was known.** Weather of month t is dated the last day of t. The readings of the last evening are public
only the next morning, but the return starts at the close of the first trading day of t+1, a day later.

## 4. Portfolio construction
5 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day after the signal.

## 4b. Specification read by the code
```yaml
edge: Weather in the accounts
signal: weather_news
direction: 1
n_bins: 5
weighting: vw
universe: all
needs: []
uses_accounts: true
timing_specific: true
published_sample: ["2015-12", "2023-10"]
variants:
  - {label: equal weight, weighting: ew}
  - {label: learned from sales, signal: weather_sales}
  - {label: deciles, n_bins: 10}
```

`timing_specific`: the signal is about the next report. One month later that report is often out, and its quarter has
left the signal. The one-month-delay check is therefore reported but is not a pass rule.

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Equal weights.
2. Learned from sales instead of profits.
3. Deciles.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

All companies share the same weather, so the learning has one draw of it per quarter, about 7 in the first model
(December 1986), 19 in the one of December 1989 and 130 in the last, however many companies there are.

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable, which is no evidence either way.
The weather does not predict profits (section 1b): the explanation is wrong, whatever the returns.

## 9. Red team list
- A handful of industries may carry it: electric and gas utilities, gas distribution, retail, suppliers of farms. We
  predict that they do, so the edge is then a bet on few industries and may fail the check for "one industry".
- Energy prices move with the weather at once, so part of the effect is in prices within days.
- Cold winters lift gas prices and energy stocks together: the signal may be momentum of energy stocks (H004, H015).
- Coefficients are larger for companies with volatile profits, so both extreme groups hold about 2.7 times as volatile companies
  as the middle one (simulated). It is the same on both sides, so it adds noise and not a direction.
- Weather is one draw a month for all stocks. The groups are bets on a few industries that turn around with the
  weather, and one winter can make the result.
- The weights are the population of about 2014 in every year, so growing cities in the South and West count too much
  in early years.
- NOAA's final values are slightly revised versions of what was seen live.
- The weather of the whole region is used, not that at the company's plants and customers. Foreign business is ignored.
- The Januaries of 15 years ago were colder: with a warming trend, news is mild on average.

## Notes
- Skill is measured with the weather *news* of the reported quarter, although the learning uses the weather *change*
  on a year ago. Measured with the change, pure noise shows skill: profit changes and weather changes both reverse
  after a year. In eight simulated worlds with random profits and the real weather, the change gave an average rank
  correlation of 0.08 with t-statistics of 8 to 10, and the news gave 0.00. In 60 more worlds for each of several kinds of
  random profits, with lasting industry shocks, the news never reached t = 2 (from -3.7 to 1.6).
  The trading signal uses only news and does not have this problem.
- Weather news, not the change, goes into the signal, because last year's weather is already in last year's report.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, later years sealed.

- Primary test: -0.28% a month, t = -2.38. Up to 2009: -0.36%, t = -2.54. 2010-2016: -0.05%, t = -0.30.
- Alpha (FF5 + momentum): -0.20%, t = -1.21. After costs, in stocks large enough to trade: -0.63%, t = -4.60.
- Verdict: **False (not shown).** The years from 2017 were not opened.
- The sign is wrong, and all variants have the wrong sign too (t from -1.92 to -1.19).
- **The mechanism failed first.** The weather did not predict profits: average rank correlation -0.006, t = -0.96 over 108 quarters. For sales, t = -0.07. A t of 2 was asked before looking at returns.
- So the result says that the weather cannot be read into the accounts this way, not that it does not matter.
