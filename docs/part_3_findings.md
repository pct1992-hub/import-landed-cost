# Part 3 Findings: Air or Ocean, Countries, and Budgets

**Author:** Peter Thompson
**Status:** Working results, December 31, 2026.

1. **Air rarely pays for itself on cost alone.** With the example inputs, goods would need to be worth about $35 per kilogram (coffee) to $227 (pasta) before air makes sense. Only 0.9% of import value in the past 12 months was above its product's mark.
2. **For most products, duty is a bigger budget risk than freight.** For ten of the twelve, estimated duty going back to its highest month since January 2025 would add more to landed cost than freight reaching the top of its range.
3. **Most gaps between supplier countries are product price, not freight or duty.** 38 alternatives passed the screen for a closer look, led by olive oil from Tunisia.

Everything here covers air and ocean imports, with costs up to the first US port. "The past 12 months" means November 2025 to October 2026. To price your own shipment, open the [Landed Cost Planner](https://landed-cost-planner.streamlit.app). If it's asleep, click "Yes, get this app back up!" and give it a minute. To see costs over time, open the [Import Cost Watch dashboard](https://public.tableau.com/app/profile/peter.thompson3425/viz/ImportCostWatch/FreightCostOverTime).

## When Air Makes Sense

Air makes sense on cost when its extra freight is no more than the cost of holding goods for the extra days at sea. The example inputs are 30 days by ocean, 5 days by air, and 20% a year to hold inventory. They are placeholders, not findings.

| Product | Average Ocean Value per Kg | Extra Air Freight per Kg | Holding Cost Saved per Kg | Value per Kg Where Air Makes Sense | 95% Range |
| --- | --- | --- | --- | --- | --- |
| Coffee | $7.82 | $0.25 | $0.11 | $35 | $23 to $54 |
| Olive Oil | $4.81 | $0.31 | $0.07 | $69 | $44 to $122 |
| Spirits | $3.51 | $0.27 | $0.05 | $72 | $46 to $124 |
| Cheese | $8.15 | $0.49 | $0.11 | $106 | $61 to $215 |
| Juice | $1.14 | $0.22 | $0.02 | $114 | $69 to $214 |
| Wine | $3.43 | $0.41 | $0.05 | $145 | $81 to $309 |
| Soft Drinks and Other | $0.70 | $0.21 | $0.01 | $149 | $87 to $291 |
| Sugar Candy and Gum | $3.18 | $0.41 | $0.04 | $154 | $85 to $332 |
| Soap and Body Wash | $1.91 | $0.34 | $0.03 | $159 | $89 to $335 |
| Beauty and Skin Care | $12.39 | $0.77 | $0.17 | $170 | $84 to $401 |
| Chocolate | $8.36 | $0.65 | $0.11 | $170 | $86 to $391 |
| Pasta | $2.07 | $0.43 | $0.03 | $227 | $115 to $529 |

The middle two columns are for goods at the average ocean value. The extra freight comes from the Part 1 regression, which compares goods with the same value, product code, country, weight, and period.

- **Even among goods that did fly, only 6% of the value was above the mark.** So most air freight is probably paying for something this data doesn't show, such as speed, short shelf life, or avoiding a stockout.
- **The answer depends heavily on the inputs.** For beauty and skin care, which is 85% of the air value:

| Extra Days at Sea | 10% a Year | 20% a Year | 30% a Year | 40% a Year |
| --- | --- | --- | --- | --- |
| 15 | $1,362 | $411 | $204 | $124 |
| 25 | $564 | $170 | $84 | $51 |
| 35 | $315 | $95 | $47 | $29 |
| 45 | $204 | $61 | $30 | $18 |

Beauty products that flew averaged $43 per kilogram, so only the costliest waits in this table would justify them.

- **Treat most marks as rough.** Only 878 of 159,569 lines are worth $100 or more per kilogram, so most marks sit where there is little data. Two other versions of the regression put beauty at $113 and $361. Coffee is steadier, at $32 and $35.
- **Duty is the same either way.** US customs value [leaves out ocean freight and insurance](https://www.law.cornell.edu/cfr/text/19/152.103).
- **One ocean-only fee isn't in the data.** The [harbor maintenance fee](https://www.law.cornell.edu/cfr/text/19/24.24) is 0.125% of value. Adding it would lower these marks by about 14%.

## Freight Budget for the Next 12 Months

Average freight per kilogram for November 2026 to October 2027, with the 80% range:

| Product | Ocean | Air |
| --- | --- | --- |
| Beauty and Skin Care | $0.36 ($0.30 to $0.45) | $2.38 ($1.82 to $3.90) |
| Cheese | $0.22 ($0.18 to $0.27) | $1.19 ($0.91 to $1.96) |
| Chocolate | $0.31 ($0.25 to $0.38) | $1.34 ($1.02 to $2.20) |
| Coffee | $0.11 ($0.09 to $0.14) | $1.08 ($0.82 to $1.77) |
| Juice | $0.11 ($0.09 to $0.14) | Not enough data |
| Olive Oil | $0.14 ($0.11 to $0.17) | $1.09 ($0.83 to $1.79) |
| Pasta | $0.22 ($0.18 to $0.27) | Not enough data |
| Soap and Body Wash | $0.17 ($0.14 to $0.21) | $1.03 ($0.79 to $1.69) |
| Soft Drinks and Other | $0.10 ($0.09 to $0.13) | Not enough data |
| Spirits | $0.12 ($0.10 to $0.15) | Not enough data |
| Sugar Candy and Gum | $0.21 ($0.17 to $0.26) | $0.95 ($0.72 to $1.56) |
| Wine | $0.18 ($0.15 to $0.23) | $0.94 ($0.72 to $1.55) |

- **A simple rule from these ranges:** plan for ocean freight anywhere from 18% below the forecast to 25% above it, and air from 24% below to 64% above. A company can apply those percentages to its own rates, which may differ from these averages.
- **The ranges are wide on purpose.** They come from yearly forecasts made each month from December 2019 to October 2025, so they include the 2021 and 2022 spike.
- **Check:** ranges built only from earlier years held 17 of the 18 results for November 2025 to October 2026. That is more than the 80% they aim for, because the year was calmer than the spike.
- **Typical miss:** forecasts made since December 2022 missed the yearly average by 7% for ocean and 12% for air. Earlier ones, which ran into the spike, missed by 12% and 20%.

## What Each Product Is Most Exposed To

| Product | Freight, Share of Landed Cost | Estimated Duty, Share of Landed Cost | Freight at Top of Range Adds | Duty Back at Its High Adds | Highest Monthly Duty Rate Since January 2025 |
| --- | --- | --- | --- | --- | --- |
| Soft Drinks and Other | 12.5% | 3.4% | 3.2% | 1.6% | 5.9% (December 2025) |
| Pasta | 8.7% | 9.2% | 2.2% | 4.0% | 16.1% (January 2026) |
| Juice | 8.2% | 6.8% | 2.1% | 7.2% | 16.5% (October 2025) |
| Soap and Body Wash | 7.4% | 8.5% | 1.9% | 3.3% | 14.0% (October 2025) |
| Sugar Candy and Gum | 5.8% | 6.6% | 1.5% | 1.4% | 9.1% (September 2025) |
| Wine | 4.6% | 9.1% | 1.2% | 3.6% | 14.6% (November 2025) |
| Chocolate | 3.5% | 3.7% | 1.0% | 2.9% | 7.1% (October 2025) |
| Spirits | 3.1% | 4.6% | 0.8% | 2.3% | 7.4% (September 2026) |
| Beauty and Skin Care | 3.0% | 10.9% | 1.2% | 3.2% | 16.4% (October 2025) |
| Olive Oil | 2.6% | 7.2% | 0.7% | 7.8% | 16.7% (December 2025) |
| Cheese | 2.6% | 10.4% | 0.8% | 4.8% | 17.4% (April 2026) |
| Coffee | 1.4% | 0.0% | 0.4% | 20.0% | 20.3% (October 2025) |

- **Most exposed to freight:** soft drinks, pasta, juice, and soap. They are cheap per kilogram, so freight is a larger share of the cost.
- **Most exposed to duty:** beauty, cheese, pasta, and wine pay the largest share today. Coffee pays almost none now, but had the highest rate in October 2025.
- **In dollars:** at the past year's volumes, freight comes to about $1.8 billion and estimated duty to about $2.7 billion.

Shares use the freight forecast and the average duty rate for August to October 2026. The last two columns show what could happen, not what is expected.

## Where Another Country Is Worth a Look

This compares ocean suppliers of the same 6-digit code with the code's largest supplier. Of 171 alternatives with at least 5% of a code's weight, 38 passed every part of the screen: landed cost at least 5% lower, lower in at least three quarters of the months, and lower freight and duty at the same product price.

These seven had at least $20 million in imports and saved at least 3% of landed cost on freight and duty alone:

| Product Code | Alternative | Largest Supplier | Landed Cost Gap | Freight and Duty Gap per Kg, Same Price |
| --- | --- | --- | --- | --- |
| Virgin olive oil (1509V) | Tunisia | Spain | -25% | -$0.47 |
| Other olive oil (1509.90) | Tunisia | Spain | -17% | -$0.39 |
| Filled chocolate bars (1806.31) | Germany | Croatia | -32% | -$0.66 |
| Vodka (2208.60) | Ireland | France | -45% | -$0.18 |
| Vodka (2208.60) | Sweden | France | -55% | -$0.13 |
| Bar soap (3401.11) | South Korea | China | -35% | -$0.32 |
| Bar soap (3401.11) | Turkey | China | -30% | -$0.36 |

- **Read the last column first.** It holds product price constant, so it shows only freight and duty. The landed cost gap also includes price, and a lower price may mean lower quality or a different product.
- **Price was the larger part of the gap for 159 of the 171 alternatives.**
- **Duty rates can change quickly.** These use August to October 2026. More duties were [proposed on December 3, 2026](tariff_timeline.md) and are not in effect.
- **Canada isn't ranked,** because its duties and import bans changed up to the last month of the data.

## Limits

- These are averages across all importers, not quotes for one shipment.
- Air and ocean carry different goods, and the regression can't adjust for everything. The extra freight is not the price of switching a given shipment.
- Country means where goods were made, not where they shipped from.
- The screen looked at many alternatives, so a few may have passed by chance.
- Estimated duty is not duty paid, and it leaves out refunds. Duty rates include goods that came by truck and rail.
