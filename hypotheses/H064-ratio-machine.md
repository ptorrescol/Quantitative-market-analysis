# H064: Ratio machine

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: Decayed. It passed every check on 1990-2016 and missed the final exam. See the results at the end.

## 1. Hypothesis
Take every item of the accounts, make all ratios a simple rule can make (1,872), and let the past decide which of them
count. Companies with a high score earn more over the next months than companies with a low score.

## 1b. Mechanism and its predictions
Accounts are long and slow to read. Investors follow profits and a few famous ratios. What the other lines say about
growth, financing and the quality of profits reaches prices late.

1. It fades slowly: holding for six months keeps at least half of the monthly return (table: holding_period).
2. It is not one industry: every stock is compared with its own industry (tables: cuts, concentration).
3. It is more than the known accounting edges: an alpha against market, size, value, profitability, investment and
   momentum remains (tables: alphas, fama_macbeth).

## 2. Source
Read on the web on 2026-12-24. Pages were read through a tool that sums them up, so numbers were not compared with
the typeset tables.

**For.**
- Yan and Zheng (2017), "Fundamental Analysis and the Cross-Section of Stock Returns: A Data-Mining Approach", Review
  of Financial Studies 30(4). 240 items, 76 ways to combine them with 15 measures of size, 18,113 signals, 1963-2013. Many
  signals predict returns beyond luck, clearly more in small stocks and with equal weights.
- Li, Rossi, Yan and Zheng (2025), "Machine learning from a 'Universe' of signals: The role of feature engineering",
  Journal of Financial Economics 172. The same signals, learned year by year, tested on 1987-2019, financial companies left
  out. The closest study to this one. Boosted trees with value weights: 0.40% a month (t = 2.34, yearly Sharpe ratio 0.30).
  A simple ranking of signals by their own past did better: 0.80% (t = 6.60, 1.17). That second number belongs to a
  portfolio of very many portfolios, not to one sort of stocks as here.
- Chen, Lopez-Lira and Zimmermann, "Does Peer-Reviewed Research Help Predict Stock Returns?" (arXiv 2212.10317). About
  29,000 mined ratios keep about half of their average return out of sample, as published predictors do.

**Against.**
- The same paper: with value weights the extreme ratios lose about 60%, and predictability is "much weaker post-2004".
- "High-Throughput Asset Pricing" (arXiv 2311.10685): predictability is "concentrated in accounting strategies, small
  stocks, and pre-2004 periods". Its best 1% of 136,000 strategies earned 8.17% a year in 1983-2005 and 2.03% in 2005-2020.
- Chordia, Goyal and Saretto (2020), "Anomalies and False Rejections", Review of Financial Studies 33(5): over two million
  random strategies. A t-statistic of about 3.8 is needed for alphas and 3.4 for regressions once the search is counted.
- Gu, Kelly and Xiu (2020), Review of Financial Studies 33(5): the strongest predictors are price trends, liquidity and
  volatility, not accounts.

End of the sample and publication month for the before/after comparison are those of Li and co-authors: 2019-06 and
2025-10 (the month follows from the volume number, not checked). So 1990-2016 lies inside the published sample.

## 3. Signal definition
Code: `src/edgetest/ratios.py`.

**Ratios.** x is one of 47 items: 21 from the balance sheet, 26 flows. y is one of 12 measures of size: total assets,
current assets, inventories, plant, total liabilities, current liabilities, long-term debt, common equity, invested
capital, sales, cost of goods, overheads. y must be above zero. Flows are sums of four quarters in a row. Four ways:

| Way | Formula | Number |
|---|---|---:|
| level | x / y | 498 |
| growth | (x now - x a year ago) / y a year ago | 564 |
| shift | x / y now - x / y a year ago | 498 |
| quarter | (flow of the newest quarter - same quarter a year ago) / y a year ago | 312 |

x over itself, and y/x when x/y is there, are left out. **Market value is not used**, neither below the line nor above:
with it the machine would mostly find value again. Items per share and the number of shares are left out, because splits
would look like news.

**Ranks.** Each month each ratio becomes a rank among all stocks with a value, from -0.5 to 0.5, minus the average rank
of the stock's industry (Fama-French 12). A missing ratio is 0, the middle. In that average a stock counts by the square
root of its market value.

**Learning.** The return of a ratio in a month is the sum of rank x weight x next return
(`fwd_ret_skip`) over investable stocks. Returns are cut at the 1% and 99% quantiles of the month and taken without what size and
beta explain. Weights are the square root of market value: between equal weights, which tiny stocks decide, and full
value weights, which twenty companies decide. Every December, from all months so far:

weights of the ratios = (S + g I)^-1 m

m is the average return of each ratio, S their covariance, g = trace(S) / (b² x months). This is the estimator
of Kozak, Nagel and Santosh (2020), "Shrinking the cross-section", Journal of Financial Economics 135(2). b is the Sharpe ratio we think the
best possible mix can have, set at 1 a year: they found about that for financial ratios, and Li and co-authors
report 1.17. It is not tuned. In words: each ratio counts by its past average, except that groups of ratios that swing
together count less.

**Why not trees or an ordinary ridge regression.** The closest study found simple use of each ratio's past better than
trees. An ordinary ridge regression treats thousands of stocks in one month as separate pieces of evidence, although they share shocks.
Here one month is one observation.

**Score.** `ratio_machine` = weights x ranks, minus what size and beta explain in that month. `ratio_average` is the same with
weights m alone. A stock needs values in at least a quarter of the ratios. Only stocks that also have accounts from a year earlier
teach. A month teaches with 20 such stocks or more, and a fit needs 36 months.

**Timing.** Statements count from the day after their report date, 90 or 120 days after the quarter without one, until
366 days after the end of their quarter, and only once the seven quarters before it that these numbers may use were public too. The fit of a December
uses months up to October: October's return ends on the first trading day of December. It is used from that December to
the next November. The first fit is of December 1989.

**History.** Our rules let accounts in from the first quarter of 1984. Growth needs two reports a year apart, so learning
starts in spring 1985 and the first fit has about 55 months, not six years. Cash flow items hardly exist before 1988.

**Financial companies** (SIC 6000-6999) get no score and teach nothing: they lack current assets, inventories and cost of
goods, and debt means something else for them. The papers above leave them out too. The coverage rule of the final exam counts non-financial
companies listed for at least two years (`ratio_eligible`).

**Data.** `processed/fundamentals.parquet`, quarterly, as first reported, through its own source `accounts` in
`configs/data.yaml`. An item that the file lacks is empty and stops nothing.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day after the signal.

## 4b. Specification read by the code
```yaml
edge: Ratio machine
signal: ratio_machine
direction: 1
n_bins: 10
weighting: vw
universe: all
coverage_among: ratio_eligible
needs: [RMW, CMA]
uses_accounts: true
published_sample: ["2019-06", "2025-10"]
variants:
  - {label: equal weight, weighting: ew}
  - {label: past averages only, signal: ratio_average}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Equal weights.
2. Each ratio weighed by its past average alone, the closest to the simple ranking that did best in the published study.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

The published range for this idea with value weights runs from 0.30 to 1.17, and 27 years at 0.30 give t of about 1.6.
We expect about 0.4 to 0.5, so t of about 2 to 2.5. **Our odds:** 20% to clear t = 3 in 1990-2009, 20% in 1990-2016, 15% for
both. If it does, two in three that investable stocks still pay after costs, because the score moves
slowly. With equal weights the odds are better, but tiny stocks would carry that result.

The first fits learn from less than five years. If the machine works, it should work better from about 2000 on, just
when the published papers see such edges fade.

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
- **Known edges in new clothes.** Asset growth, accruals, profitability, share issuance and net operating assets can all be put
  together from these ratios. The log shows the average rank correlation of the score with each of them (up to 2016, no returns). The
  alphas and Fama-MacBeth decide. H023 passed already: if the machine is mostly that, it adds nothing.
- **Later years not quite unseen.** When this was written we knew that net operating assets had worked on 2017-2025. If the
  score leans on it, the final exam is a little less clean than for other ideas.
- **Decay after 2003**, as the papers above found.
- **Choices made by people who know the literature.** Items, ways, industry adjustment and the belief of 1 were chosen in 2026.
  No version was tried on real returns, but published results for 1990-2016 were known.
- **Small stocks.** Learned from investable stocks, traded in all.
- **Early data.** Items that few companies reported before 1990 teach little; their portfolios are small and count less by themselves.
- **Hidden bets.** Size and beta are taken out, industries too, but not value: accounts without prices tend to like good or shrinking
  companies, and those can be expensive or cheap for years.
- **Costs** should be the smallest worry; one new fit every December can still turn over part of the portfolio.

## Notes
- Checked on simulated markets only, 600 companies, 20 years, six markets of each kind, five groups. One habit in the accounts pays 0.3% a
  month per standard deviation. Average t with equal weights: 3.2 with the pull and 3.0 with past averages alone. When companies
  with much debt also swing together without being paid for it: 2.4 against 1.0. With value weights the two could not
  be told apart (about 1.5 and 1.6 there), and without any effect both gave nothing (from -0.4 to 0.4). Beliefs of 0.5 and 2 gave similar
  results, 2 slightly better with equal weights; 1 stays, as it was set beforehand.
- The log names the items, measures of size and ways that carry the weight, up to 2016. It says nothing about returns.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, then 2017-2025 opened once.

- Primary test, 1990-2016: 0.81% a month, t = 4.97. 1990-2009: 0.91%, t = 4.46. 2010-2016: 0.50%, t = 2.85. **Every check passed**, so the final exam was opened.
- Final exam, 2017 to 2025, opened once: **0.43% a month, t = 1.09**, one-sided p = 0.148. The rule asks for p below 0.05 and at least half of the 1990-2009 return (0.46%). It misses both, the second one narrowly.
- After costs, in stocks large enough to trade: 0.53% (t = 3.58) in 1990-2016 and 0.29% (t = 0.78) in 2017-2025.
- About three quarters of what it earned in 2017-2025 came from one year, 2024.
- All years: 0.71%, t = 4.46. Alpha (FF5 + momentum): 0.52%, t = 3.77. After costs, in stocks large enough to trade: 0.47%, t = 3.23.
- Verdict: **Decayed.** It passed all checks except the one on new years, and that one decides.
- Variants, 1990-2016: equal weight 2.02% (t = 10.27), past averages only 0.75% (t = 4.02).
- With equal weights over all stocks, 2017-2025 still gives 0.65% (t = 4.58), and 0.45% after costs (t = 3.11). In stocks large enough to trade that is 0.15% after costs (t = 0.54), so it sits in very small companies.
- Prediction 1 held: kept for six months it still earns 0.66% a month over all years.
- Prediction 2 held: no single industry carries it (lowest t = 3.99, without technology).
- Prediction 3 held: the alpha above.
