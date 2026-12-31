# Analysis Plan: Logistics and Landed Cost

**Author:** Peter Thompson
**Status:** Approved December 31, 2026, before any model was fitted.

## The Questions

1. What does it cost per kilogram to import each product by air and by ocean, and what share of its value is that?
2. What is freight cost linked to: product, country, method, season, or year?
3. How much does estimated duty add, and how has that changed since 2024?
4. What would landed cost be from another country or by another method?
5. What range should next year's freight budget use?

## The Data

US Census Bureau monthly imports by product code: twelve products, every country, January 2017 to October 2026, downloaded December 31, 2026. There are 291,108 rows.

- All 1,416 product-months match the Census Bureau's own totals on all 15 measures.
- October 2026 matches two lines in the published trade report (FT-900, Exhibit 15): beverages at $2,008 million, and coffee, tea, cocoa, and spices at $2,268 million.

## Decisions

| Decision | Choice | Why |
| --- | --- | --- |
| 1. Products | All twelve | They fit consumer products companies |
| 2. Detail | 6-digit codes for analysis, 4-digit products in the app and dashboard. The four virgin olive oil codes are joined into one | Codes inside one product differ. Since 2023, ocean freight on wine runs from $0.12 per kilogram (bulk) to $0.18 (bottled) |
| 3. Years | January 2017 to October 2026 | Covers normal years, the 2021 and 2022 spike, and the tariff changes |
| 4. Main measure | Freight cost per kilogram, with share of value beside it | Coffee shows why. From 2019 to 2025, ocean freight per kilogram rose from $0.085 to $0.113, but its share of value fell from 2.7% to 1.4% because coffee itself got more expensive |
| 5. Minimum size | At least 1,000 kilograms and $10,000 for each 6-digit code, country, method, and month. Leave out lines with zero charges | Keeps over 98% of air value and over 99.9% of ocean value. The highest air rate drops from $3,130 to $35 per kilogram |
| 6. Costs not in the data | Users enter them. Trucking, broker, and warehouse start at zero. Examples: 30 days by ocean, 5 days by air, and 20% a year to hold inventory | The data has none of these. The examples are placeholders, not findings, and will be labeled that way |
| 7. Import ban (new) | Keep Canada's history. Show a dated notice instead of a price for any Canadian drink or cheese the ban covers | An estimate would suggest a shipment that may not be allowed |

## Measures

- **Freight per kilogram:** charges divided by weight, for air and ocean separately.
- **Freight share:** charges divided by value. This is the only freight measure for truck, rail, and other.
- **Duty rate:** estimated duty divided by the value cleared for sale, never by the value that arrived.
- **Landed cost per kilogram:** value, freight, and estimated duty per kilogram, up to the first US port. Duty isn't split by method in the data, so each product and country's duty rate is applied to both methods.

Totals and averages are weighted: total charges divided by total kilograms, not an average of rates.

## Part 1: Explain the Past

**Regression.** The log of freight per kilogram on the log of value per kilogram, the log of weight, method, 6-digit code, country, calendar month, and year. The effect of value per kilogram can differ by method. Uncertainty is grouped by product and by country.

- Results describe what freight cost goes with, not what causes it.
- Weight is on both sides of the equation, so errors in weight can distort the value and weight effects. The report will say so.
- 2021 and 2022 stay in, with their own year effects. A second run leaves them out.

**Landed cost bridge.** Splits the change in landed cost per kilogram between two years into product price, freight, duty, and country mix. The four parts must add up exactly. It covers air and ocean only, because truck and rail have no weight.

**Duty.** Monthly estimated rates since January 2024, shown beside a dated tariff timeline built from official notices and rechecked before publishing.

## Part 2: Predict Freight per Kilogram

- **What is predicted:** each 4-digit product, country, and method, 1 to 12 months past the latest data.
- **Which combinations:** those that meet the minimum size in at least 12 of the last 24 months. Today that is 136 by air (98% of air value) and 660 by ocean (99.9% of ocean value). The rest show "not enough data."
- **Final test period:** November 2025 to October 2026, used once at the end. Choices are made on earlier months only.
- **What was known at the time:** each forecast uses only months already released, allowing about five weeks for new data. Later revisions can't be undone, because the Census Bureau's old versions weren't saved.
- **Baselines:** the average of the last three months, and the same month last year.
- **Compared with:** the regression first. One gradient boosting model comes after the first version is published.
- **Main score:** average absolute error in dollars per kilogram, weighted by kilograms and shown by months ahead. Median percent error is shown beside it.
- **Winning rule:** a model replaces the better baseline only if its error is at least 5% lower in the test period. Otherwise the baseline is used, and the report says so.
- **Ranges:** 80% ranges built from errors made before the test period. They pass if 75% to 85% of test results fall inside. If not, the report gives the actual figure and the ranges are widened.
- **A limit to state:** there is only one 12-month-ahead test per combination, so long-range results are less certain.

## Part 3: Decide

- **Air or ocean:** compare at the same value per kilogram, then add the cost of holding inventory for the extra days at sea. Report the value per kilogram where air starts to make sense, and how it moves with the example inputs.
- **Switch countries:** compare landed cost for the same 6-digit code. Say that quality and product type may differ.
- **Budget range:** a range for each product, plus which products are most exposed to freight or duty.

## Checks That Could Change the Answer

1. Minimum size at 500 kilograms and $5,000, and at 5,000 kilograms and $25,000.
2. With and without 2021 and 2022.
3. With and without the 2,068 lines where charges are more than half of the goods' value. They stay in the main results because small urgent shipments can cost that much, but 457 of them have charges above the full value.

## Limitations

1. These are monthly totals across all importers, not single shipments or quotes.
2. Air and ocean carry different goods, so the gap between them is not the price of switching.
3. Country means where the goods were made, not where they shipped from. Goods from 20 landlocked countries were 93% ocean by value, so they left from a port in another country.
4. Truck, rail, and other has no weight. It is 24% of value, mostly from Canada and Mexico. For overland goods from those two countries, charges start at the point of origin rather than at a port, so they aren't directly comparable with air and ocean.
5. Duty is an estimate and leaves out refunds. The Census Bureau says it can be too high or too low. Wine and spirits may also owe federal excise tax, which the tariff schedule lists separately and this project does not add.
6. Nothing here covers delivery times or costs after the first US port.

## Changes After Approval

Any change after approval is added here with its date and reason.

- **December 31, 2026, decision 7:** the official lists show the import ban covers packaged wine and spirits and non-alcoholic beer, not cheese. The rule is the same. It just doesn't apply to cheese.
- **December 31, 2026, Part 1 details the plan left open:** each line counts equally in the regression. Each uncertainty range uses the widest of three versions (grouped by product, by country, and by both), because the combined version can come out too small. Three extra runs were added and are labeled as extra: weighted by kilograms, ocean only, and air only.
- **December 31, 2026, Part 2 choices, saved before the test year was opened:**
  - Four regressions were compared with the two baselines on targets from November 2022 to October 2025. The candidate for each method is the one with the lowest main score. For air, that is a regression on each series' recent rates, weighted by kilograms (8% better than the better baseline). For ocean, it is the Part 1 regression adjusted to each series' last three months (3% better).
  - The winning rule is applied to air and ocean separately. Ocean is over 99% of the weight, so one combined score would hide air.
  - The three-month average is total charges divided by total kilograms. If a series has no usable month in the last three, or none in the same month last year, its 12-month average is used, then its 24-month average.
  - Months when a series falls below the minimum size are not scored.
  - The 80% ranges come from the last 12 months of errors before the test year, by method, size of series, and months ahead.
- **December 31, 2026, decision 5, a data correction made after Part 1 was published and the test year was opened:**
  - Lines with charges under 0.1% of the goods' value are now left out. These charges are usually a few dollars on goods worth thousands, so they look like placeholders, not freight. They passed the rule that leaves out zero charges, and were found when some ocean forecasts came out near $0.
  - The rule removes 10,573 lines. Of those, 5,565 met the minimum size: 3.4% of the lines used and 0.2% of their value. The cutoff sits where few lines fall: 5,036 lines are under 0.03% of value, but only 529 are between 0.03% and 0.1%. Part 1 gives similar results with a cutoff at 0.5%, which is now saved as an extra run.
  - Part 1 was rerun and its findings corrected. The findings list what changed.
  - Part 2 now covers 132 air combinations (98% of air value) and 633 ocean combinations (99.9% of ocean value).
  - The Part 2 comparison on months before the test year was rerun. It picked the same regression for each method, 8% better than the better baseline for air and 3% for ocean. The winning rule and range method did not change.
  - The test year is scored a second time on the corrected data. This note was saved to GitHub before that run, and the first result is kept in `forecast_test_first_run.csv`.
- **December 31, 2026, Part 3 details the plan left open:**
  - Set before looking at results: the air or ocean mark starts from each product's own ocean average over the past 12 months, then uses the Part 1 regression. Supplier countries are compared for ocean only, using 12 months of price and freight and the latest 3 months of duty rates, because duty rates changed in July 2026. The screen for a closer look is written at the top of `src/13_compare_countries.py`. Canada is not ranked. Budget ranges use yearly forecast errors since December 2019, including the 2021 and 2022 spike.
  - Added after the first run: a budget needs at least 5 countries with a forecast, making up at least 80% of the product's weight for that method. Without this, some air budgets rested on one to three small trade routes. It removes the air budgets for juice, pasta, soft drinks, and spirits, and narrows the air range from 71% to 193% of the forecast to 76% to 164%.
- **December 31, 2026, app details the plan left open:**
  - The app prices one shipment, which can differ from the average for its product and country. So it adjusts the Part 2 forecast for the shipment's value per kilogram, using the Part 1 slopes. On the test year, this cut the typical miss for unusual ocean shipments from 59% to 47%, and made little difference for air.
  - Its ranges come from single 6-digit codes in single months, so they are wider than the Part 2 ranges. The Part 2 ranges held only 64% of ocean results and 71% of air results at that level. The app's ranges, built on the year before the test year, held 80% and 78%.
  - Duty rates cover August to October 2026. For Canada they cover October 2026 only, because its rates changed inside that window.
