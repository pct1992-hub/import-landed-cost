# Part 1 Findings: What Drives the Cost

**Author:** Peter Thompson
**Status:** Working results, December 31, 2026.

From January to October 2026, estimated duty added more per kilogram than freight for nine of the twelve products. In the same months of 2024, it was three. For similar goods, air costs about 3.8 times as much as ocean per kilogram, not the 13 times that simple averages suggest.

Everything here covers air and ocean imports that meet the minimum size in the [analysis plan](analysis_plan.md): 165,134 lines from January 2017 to October 2026. A line is one 6-digit code, country, month, and method. The Landed Cost Planner app isn't built yet, and its link will go here.

## What Freight Cost Goes With

1. **Method.** Air averages $1.81 per kilogram and ocean $0.14. But air carries goods worth $29 per kilogram, and ocean carries goods worth $3. At the same value ($5 per kilogram), product code, country, weight, and period, air is 3.8 times ocean (95% range: 2.9 to 4.9).
2. **Value.** Goods worth 10% more per kilogram cost about 4.5% more per kilogram to ship by ocean (3.8% to 5.1%). Air is almost the same. So freight takes a smaller share of value as goods get more expensive.
3. **Weight.** No clear link. Twice the weight goes with 1.2% higher freight per kilogram, with a range of -1.2% to 3.6%. These are monthly totals, not shipment sizes, so this says nothing about discounts for larger shipments. In the extra run on air lines only, twice the weight goes with 4.4% lower freight per kilogram, but that range runs from -8.5% to -0.1%.
4. **Year.** Freight in 2022 was 38% above 2019 for similar goods (14% to 67%). In the main run, 2024 to 2026 can't be told apart from 2019.
5. **Season.** Small. June, September, and October run 4% to 5% above January.

The regression explains 32% of the differences between lines. The rest likely comes from things the data doesn't show, such as contracts, carriers, routes, and shipment size. That is a warning for Part 2: a single number will often be wrong, so ranges matter.

## Checks That Could Change the Answer

| Run | Ocean Freight for 10% More Value | Air Times Ocean at $2 per Kg | At $5 | At $20 | Lines |
| --- | --- | --- | --- | --- | --- |
| Main | 4.5% | 3.8 | 3.8 | 3.8 | 165,134 |
| Without 2021 and 2022 | 4.5% | 3.9 | 3.8 | 3.8 | 131,351 |
| Minimum 500 Kg and $5,000 | 4.6% | 3.8 | 3.8 | 3.8 | 185,143 |
| Minimum 5,000 Kg and $25,000 | 3.9% | 3.6 | 3.7 | 3.8 | 128,555 |
| Without Charges Over Half of Value | 4.6% | 2.4 | 2.8 | 3.5 | 163,066 |
| Extra: Weighted by Kilograms | 4.4% | 3.3 | 3.3 | 3.3 | 165,134 |

- **Value holds up.** Every run gives 3.9% to 4.6%.
- **The air gap is less certain for cheap goods.** Leaving out lines where charges are more than half of the value cuts it from 3.8 to 2.4 at $2 per kilogram. That check removes the most expensive freight by design, so it leans low. At $20 the runs range from 3.3 to 3.8.
- **Recent years depend on the method.** Counting each kilogram equally, instead of each line, puts 2024 at 8% above 2019 (0.3% to 15.7%). For 2025 and 2026 the ranges include no change either way.

## Why Landed Cost Changed

Landed cost here is value, freight, and estimated duty per kilogram, up to the first US port. This table compares January to October 2024 with the same months of 2026.

| Product | 2024 | Product Price | Freight | Estimated Duty | Country Mix | 2026 |
| --- | --- | --- | --- | --- | --- | --- |
| Beauty and Skin Care | $19.07 | -$2.78 | -$0.08 | $1.53 | -$0.40 | $17.33 |
| Cheese | $9.06 | -$0.03 | -$0.01 | $0.60 | $0.07 | $9.68 |
| Chocolate | $7.59 | $1.29 | $0.00 | $0.68 | $0.13 | $9.69 |
| Coffee | $5.64 | $2.02 | $0.00 | $0.00 | $0.10 | $7.76 |
| Juice | $1.28 | -$0.01 | -$0.01 | $0.05 | $0.03 | $1.33 |
| Olive Oil | $8.22 | -$3.19 | -$0.01 | $0.47 | -$0.07 | $5.42 |
| Pasta | $2.43 | -$0.10 | -$0.03 | $0.21 | $0.04 | $2.54 |
| Soap and Body Wash | $2.43 | -$0.20 | -$0.02 | $0.22 | -$0.04 | $2.39 |
| Soft Drinks and Other | $1.14 | -$0.23 | -$0.01 | $0.07 | -$0.11 | $0.87 |
| Spirits | $5.44 | -$1.52 | -$0.01 | $0.26 | -$0.32 | $3.85 |
| Sugar Candy and Gum | $3.66 | -$0.01 | -$0.02 | $0.33 | $0.00 | $3.95 |
| Wine | $3.91 | -$0.32 | $0.01 | $0.33 | $0.13 | $4.06 |

- **Estimated duty changed more than freight did for all twelve products.** For coffee, both changes are under one cent.
- **Product price was the largest part for six products, and estimated duty for the other six.**
- **The 2019 to 2022 change looked different.** Freight moved more than duty for all twelve, and product price was the largest part for eleven.

Parts may not add to the cent because of rounding. The unrounded parts add up exactly. A shift between air and ocean, or between 6-digit codes, inside a country shows up in price and freight.

## Freight and Estimated Duty per Kilogram

| Product | Freight, 2024 | Freight, 2026 | Estimated Duty, 2024 | Estimated Duty, 2026 |
| --- | --- | --- | --- | --- |
| Beauty and Skin Care | $0.57 | $0.50 | $0.47 | $1.98 |
| Cheese | $0.26 | $0.24 | $0.64 | $1.26 |
| Chocolate | $0.28 | $0.29 | $0.36 | $1.05 |
| Coffee | $0.11 | $0.11 | $0.00 | $0.00 |
| Juice | $0.10 | $0.10 | $0.05 | $0.09 |
| Olive Oil | $0.15 | $0.14 | $0.03 | $0.49 |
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
- Part 1 uses every month, including the Part 2 test period. Part 2 will refit on earlier months only.
