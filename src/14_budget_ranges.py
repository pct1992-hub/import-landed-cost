"""Part 3, question 3: a freight budget range for each product, and what each product is most exposed to.

Author: Peter Thompson

A budget is the average freight per kilogram over the 12 months after the latest data. Each country's
Part 2 forecast is weighted by its kilograms over the past 12 months. The range is the middle 80% of
past yearly errors for each method, from forecasts made each month from December 2019 to October 2025. That
includes the 2021 and 2022 spike on purpose. Those rules were set before looking at results.

One rule was added after the first run: a product and method needs at least 5 countries with a forecast,
making up at least 80% of its weight. Without it, a budget could rest on one or two small trade routes.
"""

import importlib
import json
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

fm = importlib.import_module("08_forecast_models")
ORIGINS = ("2019-12-01", "2025-10-01")
MIN_COUNTRIES, MIN_WEIGHT_SHARE = 5, 0.80


def yearly(origin):
    """Forecast and actual average freight for the 12 months after one origin, by product and method."""
    p, index, months = fm.load_panel()
    winners = json.loads((fm.OUT / "forecast_winner.json").read_text(encoding="utf-8"))
    o = months.index(origin)
    d = fm.forecast(p, index, months, o, which=[winners["Air"]])
    d["used"] = np.where(d.method == "Air", d[winners["Air"]], d[winners["Ocean"]])
    d["w"] = np.nansum(p["weight_kg"][d.row.to_numpy(), o - 11:o + 1], axis=1)
    g = d.assign(top=d.used * d.w).groupby(["product", "method"])[["top", "w"]].sum()
    out = (g.top / g.w).rename("forecast").to_frame()
    total = pd.Series(np.nansum(p["weight_kg"][:, o - 11:o + 1], axis=1), index).groupby(["product", "method"]).sum()
    one = d[d.h == 1].groupby(["product", "method"])
    out["countries"], out["weight_share"] = one.size(), one.w.sum() / total
    out["enough_data"] = (out.countries >= MIN_COUNTRIES) & (out.weight_share >= MIN_WEIGHT_SHARE)
    if o + 12 < len(months):
        a = pd.DataFrame({k: np.nansum(p[k][:, o + 1:o + 13], axis=1) for k in ("charges", "weight_kg")}, index=index).groupby(["product", "method"]).sum()
        out["actual"] = a.charges / a.weight_kg
    return out.reset_index().assign(origin=origin)


def ranges(errors):
    r = np.log(errors.actual / errors.forecast).groupby(errors.method)
    return pd.DataFrame({"low": np.exp(r.quantile(0.10)), "high": np.exp(r.quantile(0.90)), "errors": r.size()})


if __name__ == "__main__":
    origins = [str(m.date()) for m in pd.date_range(*ORIGINS, freq="MS")]
    with ProcessPoolExecutor(4) as pool:
        past = pd.concat(pool.map(yearly, origins, chunksize=6), ignore_index=True)
    past["ratio"] = past.actual / past.forecast
    past.round(6).to_csv(fm.OUT / "budget_backtest.csv", index=False)
    print("without the enough-data rule:\n", ranges(past).round(3).to_string())
    past = past[past.enough_data]

    # The check: ranges from years that had ended by October 2025, tested on November 2025 to October 2026.
    known, last = past[past.origin <= "2024-10-01"], past[past.origin == "2025-10-01"]
    k = ranges(known).reindex(last.method).reset_index()
    inside = (last.ratio.to_numpy() >= k.low) & (last.ratio.to_numpy() <= k.high)
    print("inside the range in the latest year:", inside.groupby(last.method.to_numpy()).agg(["sum", "size"]).to_string())
    calm = past[(past.origin >= "2022-12-01")]
    r = ranges(past)
    print("used:\n", r.round(3).to_string(), "\nchecked version:\n", ranges(known).round(3).to_string(), "\nonly forecasts made from December 2022:\n", ranges(calm).round(3).to_string())
    print(past.assign(year=past.origin.str[:4]).groupby(["method", "year"]).ratio.quantile([.1, .5, .9]).unstack().round(2).to_string())

    now = yearly("2026-10-01").merge(r[["low", "high"]], left_on="method", right_index=True)
    now.loc[~now.enough_data, "forecast"] = np.nan
    now["low_80"], now["high_80"] = now.forecast * now.low, now.forecast * now.high
    f = pd.read_csv(fm.DATA / "freight_lines.csv", dtype={"hs6": str, "cty_code": str})
    f = f[(f.status == "Kept") & (f.month >= "2025-11-01")].groupby(["product", "method"])[["value", "weight_kg", "charges"]].sum().reset_index()
    now = now.merge(f, on=["product", "method"])
    now["last_12_months"] = now.charges / now.weight_kg
    now[["product", "method", "last_12_months", "forecast", "low_80", "high_80", "countries", "weight_share", "enough_data", "weight_kg"]].round(4).to_csv(fm.OUT / "freight_budget.csv", index=False)
    print(now[["product", "method", "last_12_months", "forecast", "low_80", "high_80", "countries", "weight_share"]].round(3).to_string(index=False))

    # Exposure: how much of landed cost freight and estimated duty make up, and how far each could move it.
    d = pd.read_csv(fm.DATA / "duty_lines.csv", dtype={"hs6": str, "cty_code": str})
    monthly = d[d.month >= "2025-01-01"].groupby(["product", "month"])[["cleared_value", "estimated_duty"]].sum()
    monthly = 100 * monthly.estimated_duty / monthly.cleared_value
    recent = d[d.month >= "2026-08-01"].groupby("product")[["cleared_value", "estimated_duty"]].sum()
    # Where air has too little data for a forecast, its past average is used here. It is under 1% of the weight.
    now["expected"] = now.forecast.fillna(now.last_12_months) * now.weight_kg
    now["at_top"] = now.expected * now.high
    e = now.groupby("product")[["value", "weight_kg", "expected", "at_top"]].sum()
    e["duty_rate_pct"] = 100 * recent.estimated_duty / recent.cleared_value
    e["highest_duty_rate_since_2025_pct"] = monthly.groupby("product").max()
    e["highest_month"] = monthly.groupby("product").idxmax().str[1].str[:7]
    e["landed_cost"] = e.value * (1 + e.duty_rate_pct / 100) + e.expected
    e["freight_pct_of_landed_cost"] = 100 * e.expected / e.landed_cost
    e["duty_pct_of_landed_cost"] = 100 * e.value * e.duty_rate_pct / 100 / e.landed_cost
    e["freight_at_top_of_range_adds_pct"] = 100 * (e.at_top - e.expected) / e.landed_cost
    e["duty_at_recent_high_adds_pct"] = e.value * (e.highest_duty_rate_since_2025_pct - e.duty_rate_pct) / e.landed_cost
    e["expected_freight_millions"], e["duty_millions"] = e.expected / 1e6, e.value * e.duty_rate_pct / 1e8
    e.round(3).to_csv(fm.OUT / "exposure.csv")
    print(e.drop(columns=["value", "weight_kg", "expected", "at_top"]).round(2).to_string())
