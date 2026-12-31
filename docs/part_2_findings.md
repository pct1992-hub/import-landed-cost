# Part 2 Findings: Predicting Freight per Kilogram

**Author:** Peter Thompson
**Status:** Working results, December 31, 2026.

For air freight, a regression beat the best simple baseline by 12.7% in the test year. For ocean freight, no regression beat it by enough, so the forecast uses the average of the last three months. Both 80% ranges passed their check, but many are wide.

The forecast covers 132 air and 633 ocean combinations of product, country, and method. To price your own shipment, open the [Landed Cost Planner](https://landed-cost-planner.streamlit.app). If it's asleep, click "Yes, get this app back up!" and give it a minute. To see costs over time, open the [Import Cost Watch dashboard](https://public.tableau.com/app/profile/peter.thompson3425/viz/ImportCostWatch/FreightCostOverTime).

## The Test

The test year is November 2025 to October 2026. Each forecast used only the months already released at the time. The models, the winning rule, and the range method were saved to GitHub before the test year was opened.

| Method | Forecast | Average Error per Kg | Median Percent Error | Inside the 80% Range | Used |
| --- | --- | --- | --- | --- | --- |
| Air | Last three months | $0.573 | 38.8% | 76.6% | No |
| Air | Same month last year | $0.667 | 43.2% | 76.9% | No |
| Air | Recent-rate regression | $0.500 | 37.5% | 78.2% | **Yes** |
| Ocean | Last three months | $0.0260 | 23.0% | 78.9% | **Yes** |
| Ocean | Same month last year | $0.0339 | 28.7% | 78.8% | No |
| Ocean | Part 1 regression, adjusted | $0.0256 | 23.4% | 79.4% | No |

A regression had to beat the better baseline by at least 5%. Errors are weighted by kilograms, so large trade routes count most.

- **Air:** the regression won in 11 of the 12 months and for all twelve products. Without the three largest combinations, it was still 9.7% better.
- **Ocean:** the chosen regression was only 1.5% better than the three-month average, which is short of 5%.

## The Test Year Was Scored Twice

After the first run, three ocean forecasts for the coming year came out near $0. They came from lines with placeholder charges of a few dollars, which are now left out ([analysis plan](analysis_plan.md), Changes After Approval). The models, the rule, and the range method did not change, and the correction was saved to GitHub before the second run.

| Result | First Run | Second Run |
| --- | --- | --- |
| Air regression compared with the better baseline | 12.7% better | 12.7% better |
| Ocean regression compared with the better baseline | 1.1% worse | 1.5% better |
| Air results inside the 80% range | 78.7% | 78.2% |
| Ocean results inside the 80% range | 78.9% | 78.9% |

The forecasts used are the same either way. The regression used for air was also tried on ocean. It was 5.0% better than the three-month average in the first run and 4.4% better in the second. It wasn't the one picked for ocean beforehand, so it isn't used. It can be tested fairly on new months as they are released.

## How Far Ahead

| Months Ahead | Air Error per Kg | Ocean Error per Kg |
| --- | --- | --- |
| 1 | $0.472 | $0.019 |
| 3 | $0.497 | $0.024 |
| 6 | $0.530 | $0.028 |
| 9 | $0.505 | $0.033 |
| 12 | $0.401 | $0.031 |

Ocean is less accurate further out. Air doesn't show a steady pattern. There is only one 12-month-ahead test for each combination, so the long-range results are less certain.

## How Wide the Ranges Are

For a forecast of $1.00 per kilogram, 7 to 12 months ahead:

| Method | Large Combinations | Medium | Small |
| --- | --- | --- | --- |
| Air | $0.58 to $1.83 | $0.43 to $2.70 | $0.29 to $2.78 |
| Ocean | $0.67 to $1.50 | $0.52 to $1.86 | $0.42 to $2.69 |

- Large means at least 25,000 kilograms a month by air, or 500,000 by ocean. Small means under 5,000 by air, or under 50,000 by ocean.
- **Use the large ocean combinations for budgeting with the most confidence.** Treat small and most air combinations as a rough guide, and get a quote.

**Example:** wine from France by ocean is forecast at $0.20 per kilogram for October 2027, with a range of $0.13 to $0.30.

## Limits

- These are forecasts of a monthly average across all importers, not quotes for one shipment.
- The ranges come from one year of errors. A shock like 2021 and 2022 could fall outside them.
- The ranges for the next 12 months use the test year's errors, so they haven't been tested themselves.
- The Census Bureau revises its data. The test used today's figures, not the ones first published.
- No Canadian wine or spirits combination by air or ocean has enough data to forecast, so the import ban doesn't remove any. The app will still show the notice. Non-alcoholic beer from Canada is also barred, so the Canadian soft drinks forecast applies only to the other drinks in that group.
- A gradient boosting model comes after the first version is published, as planned.
