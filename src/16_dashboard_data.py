"""Build the files the Import Cost Watch dashboard loads in Tableau.

Author: Peter Thompson

Freight uses the same lines as the findings (at least 1,000 kilograms and $10,000, no missing weights, and no
zero or placeholder charges). Duty uses all goods cleared for sale, by every way of shipping. Country codes in
countries.csv come from the Census Bureau's Schedule C list, with the codes Tableau knows for Kosovo (XK), and for
the Gaza Strip and the West Bank (PS): https://www.census.gov/foreign-trade/schedules/c/country.txt
"""

import importlib
import json

import numpy as np
import pandas as pd

be = importlib.import_module("12_air_or_ocean")
fm = importlib.import_module("08_forecast_models")
OUT = fm.ROOT / "data" / "processed"
PARTS = {"start": "Starting Landed Cost", "price": "Product Price", "freight": "Freight", "duty": "Estimated Duty", "country_mix": "Country Mix", "end": "Ending Landed Cost"}

countries = pd.read_csv(OUT / "countries.csv", dtype=str, keep_default_na=False)  # "NA" is Namibia, not a blank.
NAMES = countries.set_index("cty_name")


def add_country(d, column="cty_name"):
    return d.assign(country=d[column].map(NAMES.country), country_code=d[column].map(NAMES.iso2))


def monthly():
    d = be.reg.kept.groupby(["product", "cty_name", "method", "month"])[["value", "weight_kg", "charges"]].sum().reset_index()
    d["freight_per_kg"], d["freight_share_pct"] = d.charges / d.weight_kg, 100 * d.charges / d.value
    return add_country(d)[["product", "country", "country_code", "method", "month", "value", "weight_kg", "charges", "freight_per_kg", "freight_share_pct"]]


def duty():
    d = pd.read_csv(fm.DATA / "duty_lines.csv", dtype={"hs6": str, "cty_code": str})
    d = d.groupby(["product", "cty_name", "month"])[["cleared_value", "estimated_duty"]].sum().reset_index()
    d = d[d.cleared_value > 0]
    d["duty_rate_pct"] = 100 * d.estimated_duty / d.cleared_value
    return add_country(d)[["product", "country", "country_code", "month", "cleared_value", "estimated_duty", "duty_rate_pct"]]


def bridge():
    b = pd.read_csv(OUT / "app" / "bridges.csv")
    d = b.melt(["product", "from_year", "to_year"], list(PARTS), "part", "amount_per_kg")
    d["part_order"] = d.part.map({p: i for i, p in enumerate(PARTS, 1)})
    d = d.sort_values(["product", "from_year", "to_year", "part_order"])
    # Where each floating bar starts and stops. The two landed costs start at zero.
    move = d.amount_per_kg.where(d.part != "end", 0)
    stop = move.groupby([d["product"], d.from_year, d.to_year]).cumsum()
    d["bar_stop"] = stop.where(d.part != "end", d.amount_per_kg)
    d["bar_start"] = (stop - move).where(~d.part.isin(["start", "end"]), 0)
    d["part"] = d.part.map(PARTS)
    d["months_covered"] = np.where(d.to_year == 2026, "January to October of Both Years", "Full Years")
    return d[["product", "from_year", "to_year", "months_covered", "part_order", "part", "amount_per_kg", "bar_start", "bar_stop"]]


def forecast():
    d = add_country(pd.read_csv(fm.OUT / "forecast_next_12_months.csv"), "country")
    return d.rename(columns={"forecast": "estimate", "low_80": "lower_80", "high_80": "upper_80"})[
        ["product", "country", "country_code", "method", "month", "months_ahead", "estimate", "lower_80", "upper_80", "notice"]].assign(month=lambda x: x.month + "-01")


def backtest():
    winners = json.loads((fm.OUT / "forecast_winner.json").read_text(encoding="utf-8"))
    d = add_country(pd.read_pickle(fm.DATA / "test_forecasts.pkl"))
    d["forecast"] = np.select([d.method == m for m in winners], [d[w] for w in winners.values()])
    d["error"] = d.forecast - d.actual
    return d.rename(columns={"h": "months_ahead", "target": "month", "kg": "weight_kg"})[["product", "country", "method", "month", "months_ahead", "weight_kg", "forecast", "actual", "error"]]


def break_even_line():
    """For each product and value per kilogram: expected freight by ocean and air, and the most air freight that makes sense on cost."""
    b, (_, g), v = be.reg.fit(be.reg.kept)["b"][be.TERMS].to_numpy(), be.starting_points(), np.geomspace(0.5, 500, 61)
    rows = []
    for p in sorted(g.index.unique("product")):
        o = g.loc[(p, "Ocean")]
        ocean = o.freight_per_kg * (v / o.value_per_kg) ** b[0]
        rows.append(pd.DataFrame({"product": p, "value_per_kg": v, "ocean_freight_per_kg": ocean,
                                  "air_freight_per_kg": ocean + be.extra_freight(v, o.value_per_kg, o.freight_per_kg, b[None, :])[0],
                                  "break_even_freight_per_kg": ocean + v * be.HOLDING * (be.DAYS_OCEAN - be.DAYS_AIR) / 365}))
    return pd.concat(rows, ignore_index=True)


if __name__ == "__main__":
    for name, build, digits in (("monthly", monthly, 4), ("duty", duty, 3), ("bridge", bridge, 5), ("forecast", forecast, 4), ("backtest", backtest, 5), ("break_even_line", break_even_line, 5)):
        d = build()
        assert not d.drop(columns="notice", errors="ignore").isna().any().any(), f"{name} has blanks"
        d.round(digits).to_csv(OUT / f"{name}.csv", index=False, lineterminator="\n")
        print(f"{name}.csv: {len(d):,} rows, {(OUT / f'{name}.csv').stat().st_size / 1e6:.1f} MB")
