"""Part 2, step 3: forecast the 12 months after the latest data, with 80% ranges.

Author: Peter Thompson

Each method uses the winner of the test. Ranges come from the latest 12 months of errors, which are
the test year's. Canadian wine and spirits get a notice instead of a price (decision 7 in the plan).
"""

import importlib
import json

import numpy as np
import pandas as pd

fm = importlib.import_module("08_forecast_models")
ch = importlib.import_module("09_choose_forecast")
NOTICE = "Packaged wine and spirits from Canada have been barred from import since September 29, 2026"
BEER_NOTICE = "Non-alcoholic beer from Canada has been barred from import since September 29, 2026. This forecast is for the other drinks in the group"

winners = json.loads((fm.OUT / "forecast_winner.json").read_text(encoding="utf-8"))
p, index, months = fm.load_panel()
last = len(months) - 1
d = ch.prepare(fm.forecast(p, index, months, last, which=list(winners.values())))
errors = pd.read_pickle(fm.DATA / "test_forecasts.pkl")
parts = []
for method, model in winners.items():
    x = d[d.method == method].join(ch.range_table(errors[errors.method == method], model), on=["method", "size", "band"])
    assert x.low.notna().all() and x.errors.min() >= 100
    parts.append(x.assign(model=model, forecast=x[model], low_80=x[model] * np.exp(x.low), high_80=x[model] * np.exp(x.high)))
out = pd.concat(parts)
assert ((out.low_80 < out.forecast) & (out.forecast < out.high_80)).all(), "A range does not contain its forecast"
dates = pd.date_range("2026-11-01", periods=12, freq="MS").strftime("%Y-%m")
out["month"] = out.h.map(dict(zip(range(1, 13), dates)))
banned = (out.cty_name == "CANADA") & out["product"].isin(["Wine", "Spirits"])
out["notice"] = np.where(banned, NOTICE, "")
out.loc[(out.cty_name == "CANADA") & (out["product"] == "Soft Drinks and Other"), "notice"] = BEER_NOTICE
out.loc[banned, ["forecast", "low_80", "high_80"]] = np.nan
cols = ["product", "cty_name", "method", "month", "h", "size", "forecast", "low_80", "high_80", "model", "notice"]
out = out[cols].rename(columns={"cty_name": "country", "h": "months_ahead", "size": "series_size"}).sort_values(["product", "country", "method", "month"])
out.round(4).to_csv(fm.OUT / "forecast_next_12_months.csv", index=False)
print(len(out), "rows,", out.groupby("method").country.size().floordiv(12).to_dict(), "series; with a notice:", int((out.notice != "").sum() / 12))
print(out[(out["product"] == "Wine") & (out.country == "FRANCE") & out.months_ahead.isin([1, 6, 12])].drop(columns=["model", "notice"]).round(3).to_string(index=False))
