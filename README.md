# What Does It Really Cost to Import It?

**Freight, Duty, and Landed Cost for Everyday Products**

By Peter Thompson

**[Open the Landed Cost Planner](https://landed-cost-planner.streamlit.app)** to price your own shipment and compare countries and shipping methods. If it's asleep, click "Yes, get this app back up!" and give it a minute.

This project uses US Census Bureau data to show what it costs to bring twelve everyday products into the country by air and ocean: freight, insurance, and duty. It explains what goes with that cost, forecasts a freight budget range, and shows when air makes sense.

![Change in Freight and Estimated Duty per Kilogram, January to October 2024 to 2026](report/charts/freight_and_duty_change.png)

## Main Findings

- **Estimated duty now adds more to the cost of most of these products than freight does.** From January to October 2026, it came to more per kilogram than freight for nine of the twelve products. In the same months of 2024, it was three.
- **Budget freight as a range.** For November 2026 to October 2027, plan for ocean freight from 18% below the forecast to 25% above it, and air from 24% below to 64% above.
- **Duty is the bigger budget risk for ten of the twelve products.** Estimated duty going back to its highest month since January 2025 would add more to landed cost than freight reaching the top of its range.
- **For similar goods, air costs about 3.3 times as much as ocean per kilogram.** Simple averages suggest 13 times, because air carries more valuable goods.
- **Air rarely pays for itself on cost alone.** With example inputs, goods would need to be worth about $35 per kilogram (coffee) to $227 (pasta) before air makes sense.

These are averages across all importers, not quotes. Landed cost here means product value, freight, and estimated duty, up to the first US port. Data runs from January 2017 to October 2026.

## See the Results

- **App:** [Landed Cost Planner](https://landed-cost-planner.streamlit.app). Price a shipment, compare countries and methods, and download the result in Excel.
- **Dashboard:** [Import Cost Watch](https://public.tableau.com/app/profile/peter.thompson3425/viz/ImportCostWatch/FreightCostOverTime) on Tableau Public shows how freight, duty, and landed cost have moved since 2017.
- **Report:** [web page](https://pct1992-hub.github.io/import-landed-cost/report/report.html) or [PDF](report/report.pdf).
- **One-page summary:** [web page](https://pct1992-hub.github.io/import-landed-cost/report/summary.html) or [PDF](report/summary.pdf).
- **Working notes:** the [analysis plan](docs/analysis_plan.md), approved before any model was fitted, the findings for [Part 1](docs/part_1_findings.md), [Part 2](docs/part_2_findings.md), and [Part 3](docs/part_3_findings.md), and the [tariff timeline](docs/tariff_timeline.md).

## What Is in Each Folder

| Folder | What It Holds |
| --- | --- |
| sql | PostgreSQL steps, numbered in order: load, check, test for twelve common data traps, and clean |
| src | Python steps, numbered in order: download, model, forecast, decide, and build the files for the app, dashboard, and report |
| app | The app's calculations and Excel download. The screen is `streamlit_app.py` in the main folder |
| dashboard | The Tableau workbook and the script that builds it |
| report | The Quarto report and one-page summary, with their charts |
| docs | The analysis plan, findings, and tariff timeline |
| data/processed | Results, checks, and the files the app and dashboard load |
| tests | Checks on the models, app, dashboard, and report |

## How It Works

1. **Download.** Monthly imports by 6-digit product code and country come from the Census Bureau in small requests. The 291,108 rows match the Census Bureau's own totals in all 1,416 product-months.
2. **Clean.** SQL steps test for twelve ways this data can mislead, such as totals mixed in with details, and record what each rule removes.
3. **Explain.** A regression shows what freight per kilogram goes with. A cost bridge splits each change in landed cost into product price, freight, duty, and country mix.
4. **Forecast.** Regressions compete with two simple averages on a test year kept aside until the end. A regression is used only if it is at least 5% better. That happened for air, but not for ocean.
5. **Decide.** The results become a budget range, the value where air makes sense, and a list of supplier countries worth a closer look.

## How to Run It

**The app only.** It needs Python 3.13. It doesn't need an API key or a database.

```
pip install -r requirements.txt
streamlit run streamlit_app.py
```

**The whole project.** It also needs PostgreSQL, Quarto, and a free Census API key.

1. **Get a key.** [Sign up with the Census Bureau](https://api.census.gov/data/key_signup.html). The key arrives by email. Follow the steps in that email to activate it.
2. **Save it.** Copy `.env.example` to `.env` and paste the key after `CENSUS_API_KEY=`. Git ignores `.env`, so the key stays on your computer.
3. **Download the data.**

    ```
    python src/02_pull_all.py
    python src/04_build_load_files.py
    ```

4. **Load and clean it.** Run `sql/00_create_database.sql` while connected to the `postgres` database. Then connect to `landed_cost` with psql from the project folder and run `\i sql/run_all.sql`.
5. **Run the Python steps** from `src/05_build_model_data.py` to `src/16_dashboard_data.py` in order. Step 10 opens the test year only once, so add `--again` to reproduce it.
6. **Build the report.**

    ```
    pip install -r requirements-report.txt
    python src/17_report_charts.py
    quarto render
    ```

7. **Run the tests,** one file at a time, such as `python tests/test_app.py`.

The Census Bureau revises its data, so a new download may not match these results exactly.

## Data Sources

- US Census Bureau, [monthly imports by Harmonized System code](https://www.census.gov/foreign-trade/reference/guides/Guide_to_International_Trade_Datasets.pdf), and its [definitions](https://www.census.gov/foreign-trade/reference/definitions/index.html). This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau.
- [Federal Register](https://www.federalregister.gov) notices for tariff dates, linked in the [tariff timeline](docs/tariff_timeline.md).

## Limitations

- These are monthly totals, not single shipments. Shipment size, container type, and contract terms are hidden.
- Duty is an estimate. It isn't duty paid, and it leaves out refunds. Tariff rules change often, so check current rates before using it.
- There are no delivery times and no costs after the first US port, such as trucking and storage.
- Truck and rail have no weight in the data, so they are left out of the per-kilogram results.
- Different products can share one code, so part of any difference between countries or methods is the mix of goods.
