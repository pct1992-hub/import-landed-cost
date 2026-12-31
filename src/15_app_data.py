"""Build the small files the Landed Cost Planner app loads. The app never needs the API key or the database.

Author: Peter Thompson

The app prices one shipment, which can differ from the average for its product and country. So freight is
adjusted for the shipment's value per kilogram with the Part 1 slopes, and the range comes from single
6-digit codes in single months, the closest thing to one shipment in the data. That range is wider than
the Part 2 range. It was checked by building it on the year before the test year, then testing on the test year.
"""

import importlib
import json

import numpy as np
import pandas as pd

reg = importlib.import_module("06_fit_regression")
bri = importlib.import_module("07_landed_cost_bridge")
fm = importlib.import_module("08_forecast_models")
ch = importlib.import_module("09_choose_forecast")
APP = fm.ROOT / "data" / "processed" / "app"
BY = ["method", "size", "band"]
NAMES = {"Korea, South": "South Korea", "Cote D'Ivoire": "Cote d'Ivoire", "Burma": "Burma (Myanmar)", "St Kitts And Nevis": "St. Kitts and Nevis",
         "St Lucia": "St. Lucia", "St Vincent And The Grenadines": "St. Vincent and the Grenadines", "West Bank Administered By Israel": "West Bank"}


def nice(name):
    t = name.title().replace("'S ", "'s ")
    return NAMES.get(t, t.replace(" And ", " and ").replace(" Of ", " of ").replace(" The ", " the "))


def slopes(d):
    b = reg.fit(d)["b"]
    return {"Ocean": b["log_value_per_kg"], "Air": b["log_value_per_kg"] + b["log_value_per_kg_x_air"]}


def line_errors(d, winners, slope, p, index):
    """Actual over estimated freight for each 6-digit code, country, method, and month behind a forecast."""
    d = d.assign(forecast=np.select([d.method == m for m in winners], [d[w] for w in winners.values()]))
    route = pd.concat([pd.DataFrame({"origin": o, "row": np.arange(len(index)), "route_value": fm.window_rate(p, o, 24, "value")}) for o in d.origin.unique()])
    d = d.merge(route, on=["origin", "row"])[["product", "cty_name", "target", *BY, "forecast", "route_value"]]
    k = reg.kept.rename(columns={"month": "target"})[["product", "cty_name", "method", "target", "value", "weight_kg", "charges"]]
    x = d.merge(k, on=["product", "cty_name", "method", "target"])
    x["relative_value"] = x.value / x.weight_kg / x.route_value
    x["ratio"] = x.charges / x.weight_kg / (x.forecast * x.relative_value ** x.method.map(slope))
    return x


def line_ranges(x):
    g = x.groupby(BY).ratio
    return pd.DataFrame({"low": g.quantile(0.10), "high": g.quantile(0.90), "lines": g.size()})


if __name__ == "__main__":
    APP.mkdir(parents=True, exist_ok=True)
    winners = json.loads((fm.OUT / "forecast_winner.json").read_text(encoding="utf-8"))
    p, index, months = fm.load_panel()
    last = len(months) - 1

    # Check the range: build it before the test year, then see how much of the test year falls inside.
    before = slopes(reg.kept[reg.kept.month < fm.TEST_START])
    past = pd.read_pickle(fm.DATA / "selection_forecasts.pkl")
    old = line_errors(past[past.target >= "2024-11-01"], winners, before, p, index)
    test = line_errors(pd.read_pickle(fm.DATA / "test_forecasts.pkl"), winners, before, p, index)
    j = test.join(line_ranges(old), on=BY)
    inside = ((j.ratio >= j.low) & (j.ratio <= j.high)).groupby(j.method).mean()
    print("test year lines inside the range:", inside.round(3).to_dict(), "lines:", test.groupby("method").size().to_dict())

    slope = slopes(reg.kept)
    final = line_errors(pd.read_pickle(fm.DATA / "test_forecasts.pkl"), winners, slope, p, index)
    r = line_ranges(final)
    print(r.round(2).to_string())
    r.reset_index().rename(columns={"size": "route_size", "band": "months_ahead"}).round(4).to_csv(APP / "ranges.csv", index=False)
    usual = final.relative_value.quantile([0.025, 0.975])

    # Routes: twelve monthly forecasts, average value per kilogram, and size, for each product, country, and method.
    f = pd.read_csv(fm.OUT / "forecast_next_12_months.csv")
    wide = f.pivot(index=["product", "country", "method", "series_size"], columns="month", values="forecast").reset_index()
    info = index.to_frame(index=False).set_axis(["product", "country", "method"], axis=1)
    info["value_per_kg"], info["kg_past_year"] = fm.window_rate(p, last, 24, "value"), np.nansum(p["weight_kg"][:, last - 11:], axis=1)
    routes = wide.merge(info, on=["product", "country", "method"]).rename(columns={"series_size": "route_size"})
    routes["country"] = routes.country.map(nice)
    routes.round(4).to_csv(APP / "routes.csv", index=False)

    # Duty: August to October 2026. Canada uses October only, because its rates changed inside that window.
    d = pd.read_csv(fm.DATA / "duty_lines.csv", dtype={"hs6": str, "cty_code": str})
    d = d[(d.month >= "2026-08-01") & ((d.cty_name != "CANADA") | (d.month == "2026-10-01"))]
    d = d.groupby(["product", "cty_name"])[["cleared_value", "estimated_duty"]].sum().reset_index()
    d = d[d.cleared_value >= 10000]
    d["duty_rate_pct"] = 100 * d.estimated_duty / d.cleared_value
    d["period"] = np.where(d.cty_name == "CANADA", "October 2026", "August to October 2026")
    d["country"] = d.cty_name.map(nice)
    d[["product", "country", "duty_rate_pct", "period"]].round(3).to_csv(APP / "duty.csv", index=False)

    # Bridges for every pair of years. Pairs that include 2026 use January to October of both years.
    rows = []
    for product in sorted(bri.lines["product"].unique()):
        for y0 in range(2017, 2026):
            for y1 in range(y0 + 1, 2027):
                b = bri.bridge(product, y0, y1, 10 if y1 == 2026 else 12)
                rows.append([product, y0, y1, *b[:6]])
    pd.DataFrame(rows, columns=["product", "from_year", "to_year", "start", "price", "freight", "duty", "country_mix", "end"]).round(5).to_csv(APP / "bridges.csv", index=False)

    about = {"data_through": "October 2026", "built_on": "December 31, 2026", "slope": {k: round(v, 4) for k, v in slope.items()},
             "usual_relative_value": [round(v, 3) for v in usual], "range_check_pct": {k: round(100 * v, 1) for k, v in inside.items()}}
    (APP / "about.json").write_text(json.dumps(about, indent=2) + "\n", encoding="utf-8")
    print(about, len(routes), "routes,", len(d), "duty rates,", len(rows), "bridges")
    print(routes[(routes["product"] == "Wine") & routes.country.isin(["France", "Italy"])].round(3).to_string())
    print(sorted(set(routes.country) | set(d.country)))
