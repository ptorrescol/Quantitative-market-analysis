# H060: Chart reader

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25. Verdict: Decayed. See the results at the end.

## 1. Hypothesis
The shape of a stock's price chart over the last 60 trading days says something about its return in the next month.
A model that has learned from earlier years which shapes came before good returns picks better stocks than chance.

## 1b. Mechanism and its predictions
Many traders look at charts and act on recent shapes: they overreact to some and copy others. Prices are pushed away
from value and come back, or follow through, over the next weeks. Few investors trade against this where trading is
expensive.

1. It is stronger among small stocks (table: cuts, size).
2. It fades quickly when held longer (table: holding_period).

## 2. Source
Jiang, Kelly and Xiu, "(Re-)Imag(in)ing Price Trends", Journal of Finance 78(6), December 2023. Neural network on chart
images, trained on 1993-2000, tested on 2001-2019. Equal-weighted monthly long-short portfolios before costs: yearly
Sharpe ratio of 2.16 for 20-day charts, with a turnover of 173% a month, and 1.29 for 60-day charts, with 155%.
End of the original sample and publication month used for the before/after comparison: 2019-12 and 2023-12.

**This is a different model.** Ours has fixed random pattern detectors and a linear regression (the idea of ROCKET,
Dempster, Petitjean and Webb 2020) instead of a trained neural network, 60-day charts, one more trading day between
signal and trade, value weights in the main test, and a new fit every year. Their numbers need not carry over, and a
failure here would not show that theirs are wrong.

## 3. Signal definition
Code: `src/edgetest/charts.py`.

- **Chart.** The last 60 trading days up to the month end, as five lines: close, high, low, average close of 20 days,
  volume. Prices are chained with returns without dividends, so splits vanish. High and low use the same day's factor and
  fall back to the close when missing, on the wrong side of the close, or more than five times away from it. The open is
  not used (missing before mid 1992). Prices are scaled from 0 to 1 between the window's lowest low and highest high,
  volume by the window's maximum. At least 55 of the 60 days need a price, otherwise
  there is no signal. Days before a price that comes without a return (after a long halt) cannot be compared with later
  ones and count as missing. A missing day is
  a flat line without volume.
- **Detectors.** 2,000 random patterns from one fixed seed: 7, 9 or 11 points, spread over 7 to 57 days, on one to five
  random lines, with weights that sum to zero. Each gives the share of positions where it fires and its highest value. The
  level at which it fires comes from simulated random walks, never from real data. About 44% of the detectors look only
  at their 21 latest positions, because otherwise a shape two months ago and one last week would look the same.
- **Learning.** Ridge regression on the 4,000 numbers. Target: the stock's rank within the month of its next return (one
  trading day after the signal, `fwd_ret_skip`), from -0.5 to 0.5. Only investable stocks teach, every month has the same
  weight, and features are measured from their average of the month. All stocks get a prediction.
- **Timing.** One new fit every December, from 1988 on. It uses months from 1984 up to October of that year: October's
  return ends on the first trading day of December. It is used from that December to the next November. Ridge strength
  (0.1, 1, 10, 100 or 1000) is chosen by how well a model fitted on the years before predicts the last three training
  years. Then the model is fitted again on the whole training window.
- `chart` is the prediction, measured from the average investable stock. `chart_slow` is its average over the last three months, all three needed.

## 4. Portfolio construction
10 groups on NYSE breakpoints, value-weighted, all stocks, rebalanced monthly, traded one day
after the signal. Equal weights and investable stocks are reported for every edge.

## 4b. Specification read by the code
```yaml
edge: Chart reader
signal: chart
direction: 1
n_bins: 10
weighting: vw
universe: all
needs: [MOM]
timing_specific: true
published_sample: ["2019-12", "2023-12"]
variants:
  - {label: equal weight, weighting: ew}
  - {label: three-month average, signal: chart_slow}
  - {label: investable stocks, universe: investable}
```

## 5. Primary test (exactly one)
Mean monthly return of the predicted-high minus the predicted-low group, Newey-West
t-statistic with 12 lags. Hurdle: t ≥ 3 in the predicted direction, in development
(1990-2009) and in the full sample.

## 6. Declared variants
1. Equal weight, closer to the paper.
2. Average of the last three predictions, to trade less.
3. Investable stocks only, the ones the model learned from.

## 7. Power
To reach t = 3 the edge needs a yearly Sharpe ratio of about 0.67 in development
(20 years) and 0.58 in 1990-2016 (27 years). A weaker edge can be real and still
miss the hurdle: that result will be read as "not shown", not as "shown to be zero".

**What we expect.** Probably real before costs in small stocks. Unlikely to pay after costs in investable stocks.

## 8. What would falsify it
Wrong sign, or no better than shuffled signals: False. Alpha below half the raw
return against known factors: Subsumed. Validation or holdout below half of
development: Decayed. Any stress test in protocol 5.5 failed: Fragile.

## 9. Red team list
- Short-term reversal or momentum in disguise: the chart contains both. Decided by the alphas and by Fama-MacBeth with both as controls.
- Costs. Most of the portfolio changes every month. This is the likeliest cause of death.
- Bouncing between bid and ask in small stocks (reduced by trading one day later), and prices that are only quotes.
- The learning uses returns from inside the development sample. They are always earlier than the month they predict, but the design (60 days, 2,000 detectors, yearly fits) was chosen by people who know the paper.
- A lucky seed: another set of random detectors would give another result. The seed was fixed before any real data and no other was tried.
- The first fits learn from less than five years, 1984 to 1988, with one crash in them.

## Notes
- The signal is trained to predict exactly the coming month, and charts change completely within three. So the one-month-delay check is reported but is not a pass rule (`timing_specific`). This makes the test easier to pass, so the delayed number should be read with the verdict.
- The paper's test years, 2001-2019, overlap our development, validation and holdout. For this edge no year before 2020 is clean of published research, and 1990-2016 all lies before publication.
- Months from 1984 to 1989 only teach the model. No return before January 1990 is reported.
- The log shows the chosen ridge strength of every fit up to 2016, and nothing about how well the predictions did.
- Nasdaq volume was counted differently until January 2004. The scaling removes this except in windows that contain a change (early 2001, 2002 and 2004), and in windows in which a stock moved between Nasdaq and another exchange before 2004.

## Amendments
- (none)

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016, later years sealed.

- Primary test: 0.97% a month, t = 4.68. Up to 2009: 1.30%, t = 5.85. 2010-2016: 0.02%, t = 0.09.
- Alpha (FF5 + momentum): 0.98%, t = 4.42. After costs, in stocks large enough to trade: 0.18%, t = 1.18.
- Verdict: **Decayed.** The years from 2017 were not opened.
- Variants: equal weight 2.27% (t = 8.55), three-month average t = 3.88, investable stocks 0.87% (t = 4.62), all before costs. With equal weights it still earned 1.26% a month in 2010-2016 (t = 4.84) and 0.69% after costs, but in stocks large enough to trade only 0.27% after costs (t = 1.29).
- Prediction 1 held: 2.10% a month among the smallest stocks, 0.62% among the largest.
- Prediction 2 held: kept for three months it earns 0.48% a month, for a year 0.02%.
- Reading: past charts did carry information, but mostly where trading is expensive, and among larger companies it was gone after 2009.
