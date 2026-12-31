# Part 1 Findings: What Drives the Cost

**Author:** Peter Thompson
**Status:** Working results, December 31, 2026. Corrected the same day (see Correction below).

From January to October 2026, estimated duty added more per kilogram than freight for nine of the twelve products. In the same months of 2024, it was three. For similar goods, air costs about 3.3 times as much as ocean per kilogram, not the 13 times that simple averages suggest.

Everything here covers air and ocean imports that meet the rules in the [analysis plan](analysis_plan.md): 159,569 lines from January 2017 to October 2026. A line is one 6-digit code, country, month, and method. To price your own shipment, open the [Landed Cost Planner](https://landed-cost-planner.streamlit.app). If it's asleep, click "Yes, get this app back up!" and give it a minute. To see costs over time, open the [Import Cost Watch dashboard](https://public.tableau.com/app/profile/peter.thompson3425/viz/ImportCostWatch/FreightCostOverTime).

## Correction

The first version included 5,565 lines with charges under 0.1% of the goods' value, usually a few dollars. Those look like placeholders, not freight, so they are now left out. They held 0.2% of the value.

| Result | First Version | Corrected |
| --- | --- | --- |
| Air compared with ocean, similar goods at $5 per kilogram | 3.8 times | 3.3 times |
| Ocean freight per kilogram for 10% more value | 4.5% higher | 3.8% higher |
| Freight per kilogram for twice the weight | No clear link | 4.6% lower |
| Freight in 2022 compared with 2019 | 38% higher | 50% higher |
| Freight in 2024 to 2026 compared with 2019 | No clear difference | 8% to 10% higher |
| Differences between lines explained | 32% | 58% |

The duty finding is the same, and no landed cost in the table below moved by more than 1%.

## What Freight Cost Goes With

1. **Method.** Air averages $1.83 per kilogram and ocean $0.14. But air carries goods worth $29 per kilogram, and ocean carries goods worth $3. At the same value ($5 per kilogram), product code, country, weight, and period, air is 3.3 times ocean (95% range: 2.5 to 4.3).
2. **Value.** Goods worth 10% more per kilogram cost about 3.8% more per kilogram to ship by ocean (3.2% to 4.4%). Air is close, at 4.0%. So freight takes a smaller share of value as goods get more expensive.
3. **Weight.** Twice the weight goes with 4.6% lower freight per kilogram (3.1% to 6.1% lower). These are monthly totals, not shipment sizes, so this isn't a measure of discounts for larger shipments.
4. **Year.** Freight in 2022 was 50% above 2019 for similar goods (32% to 70%). From 2024 to 2026 it was 8% to 10% above 2019, but the low end of each range is under 2%.
5. **Season.** Small. June to November run 2% to 4% above January.

The regression explains 58% of the differences between lines. The rest likely comes from things the data doesn't show, such as contracts, carriers, routes, and shipment size. A single number will often be wrong, so ranges matter in Part 2.

## Checks That Could Change the Answer

| Run | Ocean Freight for 10% More Value | Air Times Ocean at $2 per Kg | At $5 | At $20 | Lines |
| --- | --- | --- | --- | --- | --- |
| Main | 3.8% | 3.2 | 3.3 | 3.4 | 159,569 |
| Without 2021 and 2022 | 3.8% | 3.4 | 3.4 | 3.4 | 126,884 |
| Minimum 500 Kg and $5,000 | 3.9% | 3.3 | 3.4 | 3.4 | 177,820 |
| Minimum 5,000 Kg and $25,000 | 3.6% | 3.2 | 3.3 | 3.5 | 125,471 |
| Without Charges Over Half of Value | 3.8% | 2.2 | 2.5 | 3.1 | 157,501 |
| Extra: Without Charges Under 0.5% of Value | 4.0% | 3.3 | 3.3 | 3.4 | 156,814 |
| Extra: Weighted by Kilograms | 4.2% | 3.4 | 3.3 | 3.2 | 159,569 |

- **Value holds up.** Every run gives 3.6% to 4.2%.
- **The cutoff for placeholder charges isn't driving the result.** Raising it from 0.1% to 0.5% of value gives nearly the same answers.
- **The air gap is less certain for cheap goods.** Leaving out lines where charges are more than half of the value cuts it from 3.2 to 2.2 at $2 per kilogram. That check removes the most expensive freight by design, so it leans low.
- **Recent years are less certain.** Counting each kilogram equally, instead of each line, puts 2024 at 9% above 2019 (2% to 17%). For 2025 and 2026 those ranges include no change.

## Why Landed Cost Changed

Landed cost here is value, freight, and estimated duty per kilogram, up to the first US port. This table compares January to October 2024 with the same months of 2026.

| Product | 2024 | Product Price | Freight | Estimated Duty | Country Mix | 2026 |
| --- | --- | --- | --- | --- | --- | --- |
| Beauty and Skin Care | $19.00 | -$2.76 | -$0.08 | $1.53 | -$0.35 | $17.33 |
| Cheese | $9.07 | -$0.02 | -$0.01 | $0.60 | $0.07 | $9.70 |
| Chocolate | $7.61 | $1.29 | $0.00 | $0.68 | $0.12 | $9.70 |
| Coffee | $5.64 | $2.02 | $0.00 | $0.00 | $0.10 | $7.76 |
| Juice | $1.28 | -$0.01 | -$0.01 | $0.05 | $0.03 | $1.33 |
| Olive Oil | $8.22 | -$3.19 | -$0.01 | $0.47 | -$0.07 | $5.43 |
| Pasta | $2.43 | -$0.10 | -$0.03 | $0.21 | $0.04 | $2.55 |
| Soap and Body Wash | $2.43 | -$0.19 | -$0.02 | $0.22 | -$0.05 | $2.39 |
| Soft Drinks and Other | $1.14 | -$0.23 | -$0.01 | $0.07 | -$0.11 | $0.87 |
| Spirits | $5.44 | -$1.53 | -$0.01 | $0.26 | -$0.32 | $3.85 |
| Sugar Candy and Gum | $3.66 | -$0.01 | -$0.02 | $0.33 | $0.00 | $3.95 |
| Wine | $3.92 | -$0.32 | $0.01 | $0.33 | $0.13 | $4.07 |

- **Estimated duty changed more than freight did for all twelve products.** For coffee, both changes are under one cent.
- **Product price was the largest part for six products, and estimated duty for the other six.**
- **The 2019 to 2022 change looked different.** Freight moved more than duty for all twelve, and product price was the largest part for eleven.

Parts may not add to the cent because of rounding. The unrounded parts add up exactly. A shift between air and ocean, or between 6-digit codes, inside a country shows up in price and freight.

## Freight and Estimated Duty per Kilogram

| Product | Freight, 2024 | Freight, 2026 | Estimated Duty, 2024 | Estimated Duty, 2026 |
| --- | --- | --- | --- | --- |
| Beauty and Skin Care | $0.57 | $0.50 | $0.47 | $1.98 |
| Cheese | $0.26 | $0.24 | $0.65 | $1.26 |
| Chocolate | $0.29 | $0.29 | $0.36 | $1.05 |
| Coffee | $0.11 | $0.11 | $0.00 | $0.00 |
| Juice | $0.10 | $0.10 | $0.05 | $0.09 |
| Olive Oil | $0.15 | $0.14 | $0.03 | $0.50 |
| Pasta | $0.22 | $0.19 | $0.08 | $0.28 |
| Soap and Body Wash | $0.17 | $0.16 | $0.06 | $0.28 |
| Soft Drinks and Other | $0.11 | $0.10 | $0.01 | $0.07 |
| Spirits | $0.13 | $0.12 | $0.00 | $0.25 |
| Sugar Candy and Gum | $0.21 | $0.19 | $0.22 | $0.56 |
| Wine | $0.17 | $0.18 | $0.05 | $0.38 |

Both years cover January to October. Monthly duty rates by product and for the five largest source countries are in `data/processed/results/`, to read beside the [tariff timeline](tariff_timeline.md).

## Limits

- These are links, not causes.
- Weight is used on both sides of the regression, so errors in reported weight can distort the value and weight results.
- Each line counts equally in the main run, so small trade routes count as much as large ones.
- Uncertainty is grouped by twelve products and by country. Twelve is a small number of groups, so treat the ranges as approximate. Grouping by 6-digit code instead gives similar ranges.
- Estimated duty is not duty paid, and it leaves out refunds. The rate for each product and country includes goods that came by truck and rail.
- Part 1 uses every month, including the Part 2 test period. Part 2 refits on earlier months only.
