# Registry of every test run on real data

Every hypothesis and every variant run on real data is listed here, including
failures. Nothing is ever removed. This count feeds the multiple-testing
corrections and the deflated Sharpe ratio (see docs/TESTING_PROTOCOL.md, section 6).

| ID | Edge | Variant | Sample | Date run | Commit | Primary t | Notes |
|---|---|---|---|---|---|---|---|
| H001 | Low beta | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 2.09 |  |
| H001 | Low beta | quintiles | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.90 |  |
| H002 | Size | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.47 |  |
| H002 | Size | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.92 |  |
| H003 | Value | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | -0.02 |  |
| H003 | Value | earnings to price | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.81 |  |
| H003 | Value | cash flow to price | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.71 |  |
| H004 | Momentum 12-1 | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.69 |  |
| H004 | Momentum 12-1 | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.26 |  |
| H004 | Momentum 12-1 | quintiles | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.11 |  |
| H005 | Short-term reversal | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | -0.62 |  |
| H005 | Short-term reversal | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 2.00 |  |
| H006 | Gross profitability | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.85 |  |
| H006 | Gross profitability | operating profitability | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.07 |  |
| H007 | Asset growth | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.67 |  |
| H007 | Asset growth | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 3.33 |  |
| H008 | Accruals | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 2.72 |  |
| H008 | Accruals | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 3.26 |  |
| H009 | Net share issuance | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.56 |  |
| H009 | Net share issuance | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 3.73 |  |
| H010 | Post-earnings drift | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 2.07 |  |
| H010 | Post-earnings drift | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 5.62 |  |
| H010 | Post-earnings drift | investable stocks | 1990-2016 | 2026-12-22 | 289264c9f839 | 2.28 |  |
| H011 | Earnings-announcement premium | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 2.92 |  |
| H011 | Earnings-announcement premium | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 2.50 |  |
| H012 | Idiosyncratic volatility | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 1.03 |  |
| H012 | Idiosyncratic volatility | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.45 |  |
| H012 | Idiosyncratic volatility | investable stocks | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.45 |  |
| H013 | Lottery stocks (MAX) | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.66 |  |
| H013 | Lottery stocks (MAX) | average of five largest days | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.46 |  |
| H014 | 52-week high | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.10 | 34 months without a top group (ties at the high); fifths have none missing, t = 0.44 |
| H014 | 52-week high | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.71 |  |
| H015 | Industry momentum | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.22 |  |
| H015 | Industry momentum | three groups | 1990-2016 | 2026-12-22 | 289264c9f839 | 0.65 |  |
| H016 | Return seasonality | primary | 1990-2016 | 2026-12-22 | 289264c9f839 | 2.05 |  |
| H016 | Return seasonality | equal weight | 1990-2016 | 2026-12-22 | 289264c9f839 | 4.05 |  |
