# H063: Earnings echo

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** registered

## 1. Hypothesis
When a company reports, some other companies usually move with it and some against it. Who does can be learned from
past prices. The part of this echo that investors are slow to make shows up in the next month: stocks with a good
expected echo beat stocks with a bad one.

## 1b. Mechanism and its predictions
A report says something about customers, suppliers and rivals. Investors watch the company that reports. To see whom
else it concerns, and in which direction, takes work.

1. It fades quickly when held longer, because the stock's own next report settles the question (table: holding_period).
2. It survives control for the stock's own last month and for its industry (table: double_sorts).
3. It is stronger among small stocks, which fewer people follow (table: cuts, size).

**Read before the returns.** The job log has one line that starts with `[echo]`. It gives the daily correlation between
expected and seen reactions on days when others report, with links and weights learned in earlier years only, for
1990-2016. It uses no later returns. If its average is not positive with t of at least 2, the links were not learned, and a miss says
nothing about slow investors. If it is, a miss means that prices followed at once, or that the slow part is too small to see. A high number
is expected, because stocks that move together every day also do so on report days. It is no evidence for the edge.

## 2. Source
The trading rule is ours. We found no paper that tests it, after a short search. The published evidence nearby is mixed, and part of it speaks
against the edge. We read the abstracts of these papers, not the full texts:

- For: Ramnath (2002, Journal of Accounting Research 40(5)). News of the first company of an industry to report predicts the
  returns of those that report later, in the days that follow: investors react too little.
- For: Cohen and Frazzini (2008, Journal of Finance 63(4)). Stocks follow the news of their main customers with a delay, more than
  1.5% a month. That uses named customers, not links learned from prices.
- Against: Thomas and Zhang (2008, Journal of Accounting Research 46(4)). Inside an industry, late reporters react too much
  to early ones, and give it back when they report themselves. Chung, Hrazdil and Trottier (2015, Journal of Banking & Finance 60)
  find that this overreaction has faded.
- Against: Frankel, Godigbe and Rabier (2025, Journal of Accounting Research 63(1)). Companies move together *less* on report
  days than on other days, so a report may tell less about others than people think.
- Neighbour: Chen, Chen, Chen and Li (2019, Management Science 65(1)). Buying the stock that lags its statistical partners earns money, but
  mostly through short-term reversal and industry momentum.

No comparison before and after publication is made, because no paper has this rule. Prior belief: low, about one in ten that it passes the hurdle.

## 3. Signal definition
Code: `src/edgetest/echo.py`. Data: daily returns and report dates (`rdq`) only.

**Moves.** Each day's return, cut at 25% either way, minus the average of the stock's two-digit SIC industry (industries under ten stocks are put
together) and minus the day's slopes on size and beta ranks. All three are those of the month end before. Companies in
their own report days are not in the averages. Otherwise a good report would lift the average and seem to hurt everybody else.
A move is measured in units of the stock's usual day, and cut at five units.

**Report days.** The report date, or the first trading day after it, and the next trading day. The hour of the report
is unknown. So links compare the same day: whatever day the news arrived, the two moves of that day belong together. A
quarter without a report date is not used.

**Links.** At the end of every December, two tables from the last five years. A cell is the usual move of stock j per
unit of move of company i: the sum of products over the sum of squares plus 1,000.

- *Everyday links*, from days on which neither of the two reported. Over 1,000 days for a pair with full history.
- *Report-day links*, from the days on which i reported and j did not. At most about 40 days.

Links are measured from the average of j's industry, so an echo that a whole industry shares is not in the signal: that
is what industry momentum (H015) and industry leaders (H031) test. Other share classes of the same company have no link. A stock needs 250 ordinary
days.

**Why two tables.** With 40 days a single link is known to within 0.16 if report days were as calm as others, and to about 0.09 with moves three
times as large. True links beyond the industry are perhaps 0.03.
On over 1,000 ordinary days the error is 0.03. So the everyday table can be read and the report-day table hardly can. The 1,000
in the pull is 1 / 0.03². It was set by this reasoning, not by trying.

**Weights.** Every year the seen reactions of all earlier years since 1987 are explained by the two expected
reactions, each from tables drawn before that year. Weights cannot be negative. If both are zero, only the everyday links are used, and the log shows the zeros.

**Signal.** `echo` at the end of month t: the moves of all companies on their report days of month t, times their links
to the stock, summed. Three rules:

1. Only days after the stock's own last report in the month count. Its own report settles what the earlier ones hinted at.
2. The part that goes with the stock's own return of month t is taken out: a regression in each month on 20 groups of that return
   and 20 groups of the same return minus its industry.
3. A report on the last trading day counts with that day only. The next day belongs to the next month.

`echo_missing`: the same, only for stocks whose own moves have followed the expected ones, day by day, less than the median stock.

**Why the expected echo decides, and not the missing part.** The missing part is the expected echo minus the move already
seen. The expected echo explains perhaps 1% of a stock's move. So the missing part is 99% minus the stock's own return: it is
short-term reversal (H005) under another name. In a simulated market with reversal and with echoes that arrive at once, the naive missing part
had an average t of 36. The registered signal had 0.4 there over 60 markets, so about one hundredth of the reversal is left. If investors
are slow by a similar share everywhere, the missing part is that share of the expected echo, and the expected echo ranks stocks correctly.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day after the signal.

**Final exam.** Its coverage rule counts stocks listed for 24 months or more, because younger ones often cannot be on last December's map.
A month in which no company at all reports has no signal and would end the exam early. That does not happen in real data as far as
we know, but it is the first thing to look at if the exam stays locked.

## 4b. Specification read by the code
```yaml
edge: Earnings echo
signal: echo
direction: 1
n_bins: 10
weighting: vw
universe: all
coverage_among: echo_eligible
needs: [MOM]
timing_specific: true
variants:
  - {label: equal weight, weighting: ew}
  - {label: stocks that have not followed yet, signal: echo_missing}
```

`timing_specific`: the echo is about the weeks after the reports. The one-month-delay check is reported but is not a pass rule.

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Equal weights.
2. Only stocks that have followed less than usual so far.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

The third month of each quarter has few reports, so the signal is weak in a third of the months. They all count.

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. A clearly negative result would fit Thomas and Zhang (overreaction), but
it will not be turned around and called an edge. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile. Fewer than 120 months
in development, 60 in validation or 10 stocks on a side: Not testable.

## 9. Red team list
- **Reversal in disguise.** Taken out by construction (rule 2). Checked by double sorts and Fama-MacBeth. Reversal over the last few
  days inside the month is not taken out separately.
- **Momentum of peers in disguise.** The everyday links make this partly a "stocks follow the stocks they move with" edge, limited to report
  days. Technology peers (H045) and industry momentum are its relatives. Known factors and double sorts answer part of this. No test here isolates
  the report days, so it stays partly open.
- **A common factor we did not remove.** Then links mean "exposed to the same thing", and the signal bets that this thing continues.
  In simulated markets of 4,000 stocks where 10% or 20% of a hidden factor's month carried over to the next, this alone gave a yearly Sharpe ratio of about
  0.4 or 0.8. Over 27 years that is t of about 2 or 4. So a pass may be factor momentum, not slow reading of reports, and must be reported that way unless
  the double sorts and alphas speak against it.
- **Missing report dates.** About 30% of quarters have none, mostly early. Those reports send no echo, and the stock's own reaction to them
  cannot be left out. Early years have weaker signals.
- **Wrong report dates.** Dates that are a day late miss the day of the news. We could not check how often that happens.
- **Stale prices of small stocks.** They react late because they trade late. Reduced by trading one day later; answered by the investable version.
- **Costs.** Nearly the whole portfolio changes every month. This is what sank industry leaders (H031), and the likeliest cause of death.

## Notes
- Checked on simulated markets only: a planted slow echo is found; noise, and echoes that arrive at once, give nothing. Hidden
  factors that last for months do (section 9).
- Months before January 1990 only teach the weights. No return before then is reported.
- Published work covers most of the years tested here.

## Amendments
- 2026-12-25, before any run of this edge on real data, but after the results of the third batch were known: two corrections of the code, none of the design. Size
  is now also taken out in the years before betas exist (1984 and 1985; this changes the signal of 1990 a little). All share classes of
  a company now count as reporting on the same day. The sizes of a hidden factor in section 9 come from a second round of attempts to break it.

## Results (filled in after testing)
