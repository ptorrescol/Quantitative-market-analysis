# H041: Does factory heat follow sales?

> Registered before any run on real data. After the first run this file is
> frozen. Corrections go under "Amendments" with a date and a reason.

**Registered:** 2026-12-24
**Status:** tested on 2026-12-25: not shown (t = 2.94, needed 3). See the results at the end.

## 1. Hypothesis
When a company's furnaces run hotter than usual during a quarter, its sales of that quarter, published later, grow more
than those of other companies in the same industry.

This is a check of the measurement, not an edge: **no stock return is used**, and it cannot earn a "Real" verdict. It tells how to read
[H040](H040-factory-heat.md). If heat does not follow sales, a good H040 is probably luck. If it does and H040 fails, investors
already know.

## 1b. Mechanism and its predictions
More output means more heat and more to sell.

1. The link is stronger for companies with several factories, because errors average out (table: 3 or more factories).
2. It is weaker or gone for the sales of the next quarter, once this quarter's are known (table: next quarter).

## 2. Source
Our own. In factories, heat follows the output reported to the EPA (`scripts/heat/README.md`). Here the question is whether that is still
visible in the accounts of the whole company.

## 3. Definitions
- **Heat:** as in H040, but only from images taken between the first day of the quarter and 15 days before its end, at least
  three. They count as known 15 days after the quarter ends. Quarters reported by then are left out.
- **Sales growth:** log of quarterly sales (`saleq`) over the same quarter of the year before, limited to ±1.
- **Years:** quarters that ended up to 2016.

## 4. Method
Regression of sales growth on heat (limited to ±5 degrees) and on the sales growth of the quarter before. Every company is compared
only with others of the same industry (steel, refineries, glass, cement, lime) in the same calendar quarter. This takes
out the prices of oil and steel. Errors are clustered by company and by quarter.

## 4b. Specification read by the code
```yaml
edge: Factory heat and sales
kind: sales
```

## 5. Primary test (exactly one)
The slope on heat, 1994 to 2016. Hurdle: t ≥ 3 with a positive sign.

## 6. Reported next to it, never deciding
1990-2009 and 2010-2016; without last quarter's growth; heat compared inside the industry; sales of the next quarter; companies with 3 or more factories;
without refineries; each industry.

## 7. Power
About 50 companies a quarter give at most 4,000 rows. With a spread of 1.2 degrees in heat and 20% in sales growth, a slope of about 0.8% more sales per
degree would reach t = 3 if all rows were independent. They are not, so it takes more than that.

## 8. What would falsify it
A slope with the wrong sign, or t below 3: "not shown".

## 9. Red team list
- **Prices, not output.** Answered by comparing only inside the same industry and quarter.
- **Sales from elsewhere.** Many companies sell more than what these factories make. This weakens the link and cannot create one.
- **Buying a factory** raises both sales and the number of factories. Heat is always compared with the same factory's own past, so
  a purchase does not raise it.

## Amendments
- 2026-12-24, before any result: the links between filers and stocks were corrected, see the [protocol changelog](../docs/TESTING_PROTOCOL.md#changelog). Sales count only if they were public before 2017. Signal, test and bar are unchanged.

## Results (filled in after testing)
Run of 2026-12-25, commit 63022c5, 1990-2016. No stock return was used.

- Primary test: one degree more heat goes with 0.62% more sales growth in the same quarter, **t = 2.94**. The rule asks for 3, so: **not shown.**
- 178 companies, 91 quarters, 3,803 company quarters.
- 1990-2009: 0.58%, t = 2.41. 2010-2016: 0.73%, t = 1.49. The size is similar in both, and the sign is right in all five industries.
- Without the control for last quarter's growth t is 3.69. That version was not the registered test and does not count.
- Sales of the next quarter: 0.40%, t = 1.58.
- Reading: heat probably does say something about sales, but too little to call it shown, and the stock returns of [H040](H040-factory-heat.md) show nothing.

## Can the measure be made better? (2026-12-25, after the result)
The test stays as it is. A new one would only be fair with a clearly better measure of heat, so we looked for one, judged only by the output that
factories report to the EPA, on one half of the factories (424, years to 2016). No sales or returns were used.

- We tried 18 other versions: more or fewer hot spots, weights from earlier winters, a longer past, nearby ground taken out, a weather
  model, and limits on extreme images. **None did better than the measure used here** (correlation with output 0.075, t = 4.5).
- The images are not the main problem. Two random halves of a quarter's images agree well (reliability 0.69), so even a perfect measurement would raise
  t by a factor of about 1.2.
- More years would not settle it. 2017–2025 adds about a third as many company quarters. If the link is as strong as before, t would be about 1.7.

So we did not register a second test. The link between heat and output is real but loose, and only about 50 listed companies own such factories.
