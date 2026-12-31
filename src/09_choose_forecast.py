"""Part 2, step 1: choose the regression and the range method using months before the test year only.

Author: Peter Thompson

Forecasts are made from every month from October 2022 to September 2025 and scored on
November 2022 to October 2025. The test year, November 2025 to October 2026, is never scored here.
"""

import importlib

import numpy as np
import pandas as pd

fm = importlib.import_module("08_forecast_models")
BANDS = {**{h: "1 to 3" for h in (1, 2, 3)}, **{h: "4 to 6" for h in (4, 5, 6)}, **{h: "7 to 12" for h in range(7, 13)}}


def size_groups(d):
    """Small, medium, and large series, by average monthly weight known at the origin. The cuts are fixed."""
    cuts = {"Air": [5000, 25000], "Ocean": [50000, 500000]}
    out = pd.Series("Medium", d.index)
    for method, (low, high) in cuts.items():
        out[(d.method == method) & (d.kg_24 < low)] = "Small"
        out[(d.method == method) & (d.kg_24 >= high)] = "Large"
    return out


def range_table(errors, model, share=0.80):
    """The middle 80% of past actual-to-forecast ratios, by method, size, and months ahead."""
    r = np.log(errors.actual / errors[model])
    g = r.groupby([errors.method, errors["size"], errors.band])
    return pd.DataFrame({"low": g.quantile((1 - share) / 2), "high": g.quantile(1 - (1 - share) / 2), "errors": g.size()})


def coverage(d, table, model):
    t = d[["method", "size", "band"]].join(table, on=["method", "size", "band"])
    r = np.log(d.actual / d[model])
    return (r >= t.low) & (r <= t.high)


def prepare(d):
    d["band"], d["size"] = d.h.map(BANDS), size_groups(d)
    return d


if __name__ == "__main__":
    p, index, months = fm.load_panel()
    end = months.index("2025-10-01")
    first = months.index("2022-10-01")
    d = pd.concat([fm.forecast(p, index, months, o, horizons=range(1, min(12, end - o) + 1)) for o in range(first, end)], ignore_index=True)
    d = prepare(fm.add_actuals(d, p, months, end))
    assert d.target.max() < fm.TEST_START
    d["year"] = np.select([d.target < "2023-11-01", d.target < "2024-11-01"], ["Nov 2022 to Oct 2023", "Nov 2023 to Oct 2024"], "Nov 2024 to Oct 2025")
    d.to_pickle(fm.DATA / "selection_forecasts.pkl")

    overall = fm.scores(d, fm.MODELS, ["method"])
    yearly = fm.scores(d, fm.MODELS, ["method", "year"])
    overall.round(5).to_csv(fm.OUT / "forecast_selection.csv", index=False)
    yearly.round(5).to_csv(fm.OUT / "forecast_selection_by_year.csv", index=False)
    print(overall.round(4).to_string(index=False))
    print(yearly.pivot(index="model", columns=["method", "year"], values="error_per_kg").round(4).to_string())
    ahead = fm.scores(d, fm.MODELS, ["method", "band"])
    print(ahead.pivot(index="model", columns=["method", "band"], values="error_per_kg").round(4).to_string())

    # Range check: build on earlier targets, then test on the year before the test year.
    new = d[d.year == "Nov 2024 to Oct 2025"]
    for name, old in {"all earlier errors": d[d.year != "Nov 2024 to Oct 2025"], "last 12 months of errors": d[d.year == "Nov 2023 to Oct 2024"]}.items():
        for m in fm.MODELS:
            inside = coverage(new, range_table(old, m), m)
            print(f"{name:26s} {m:46s}", inside.groupby(new.method).mean().round(3).to_dict())
    print(d.groupby(["method", "size", "band"]).size().unstack().to_string())
