"""Part 1 of the analysis plan: split the change in landed cost per kilogram between two periods.

Author: Peter Thompson

Landed cost per kilogram is value, freight, and estimated duty, for air and ocean lines that meet the
minimum size. Duty is not split by method in the data, so each product and country's duty rate is used
for both. The four parts (price, freight, duty, and country mix) add up exactly. A country that supplies
the product in only one of the two periods counts as country mix.
"""

import numpy as np
import pandas as pd

from census_api import ROOT

DATA, OUT = ROOT / "data" / "model", ROOT / "data" / "processed" / "results"
lines = pd.read_csv(DATA / "freight_lines.csv", dtype={"hs6": str, "cty_code": str})
duty = pd.read_csv(DATA / "duty_lines.csv", dtype={"hs6": str, "cty_code": str})
lines = lines[lines.status == "Kept"]
for d in (lines, duty):
    d["year"], d["m"] = d.month.str[:4].astype(int), d.month.str[5:7].astype(int)

PAIRS = [("2019 to 2022", 2019, 2022, 12), ("2024 to 2025", 2024, 2025, 12),
         ("January to October, 2024 to 2026", 2024, 2026, 10)]


def costs(product, year, last_month):
    """Each country's share of weight and its price, freight, and duty per kilogram."""
    a = lines[(lines["product"] == product) & (lines.year == year) & (lines.m <= last_month)].groupby("cty_name")[["value", "weight_kg", "charges"]].sum()
    b = duty[(duty["product"] == product) & (duty.year == year) & (duty.m <= last_month)].groupby("cty_name")[["cleared_value", "estimated_duty"]].sum()
    rate = (b.estimated_duty / b.cleared_value.where(b.cleared_value > 0)).reindex(a.index)
    out = pd.DataFrame({"share": a.weight_kg / a.weight_kg.sum(), "price": a.value / a.weight_kg, "freight": a.charges / a.weight_kg})
    out["duty"] = out.price * rate.fillna(0)
    return out, a.value[rate.isna()].sum() / a.value.sum()


def bridge(product, y0, y1, last_month):
    (a, gap0), (b, gap1) = costs(product, y0, last_month), costs(product, y1, last_month)
    names = a.index.union(b.index)
    s0, s1 = a.share.reindex(names).fillna(0), b.share.reindex(names).fillna(0)
    parts = ["price", "freight", "duty"]
    c0, c1 = a[parts].reindex(names), b[parts].reindex(names)
    c0, c1 = c0.fillna(c1), c1.fillna(c0)
    change = (c1 - c0).mul((s0 + s1) / 2, axis=0).sum()
    mix = ((s1 - s0) * (c0.sum(axis=1) + c1.sum(axis=1)) / 2).sum()
    start, end = (a.share * a[parts].sum(axis=1)).sum(), (b.share * b[parts].sum(axis=1)).sum()
    assert np.isclose(start + change.sum() + mix, end, atol=1e-9), "The parts do not add up"
    total = lambda d, k: (d.share * d[k]).sum()
    return [start, change.price, change.freight, change.duty, mix, end, total(a, "freight"), total(b, "freight"),
            total(a, "duty"), total(b, "duty"), max(gap0, gap1)]


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    rows = [[label, p] + bridge(p, y0, y1, last) for label, y0, y1, last in PAIRS for p in sorted(lines["product"].unique())]
    t = pd.DataFrame(rows, columns=["periods", "product", "start", "price", "freight", "duty", "country_mix", "end", "freight_start",
                                    "freight_end", "duty_start", "duty_end", "value_share_with_no_duty_rate"])
    t.round(5).to_csv(OUT / "landed_cost_bridge.csv", index=False)
    print(t.round(3).to_string(index=False))

    since = duty[duty.year >= 2024]
    by_product = since.groupby(["product", "month"])[["cleared_value", "estimated_duty"]].sum().reset_index()
    by_product["duty_rate_pct"] = 100 * by_product.estimated_duty / by_product.cleared_value
    by_product.round(3).to_csv(OUT / "duty_rate_by_product.csv", index=False)
    top = since.groupby(["product", "cty_name"]).cleared_value.sum().sort_values(ascending=False).groupby("product").head(5).index
    by_country = since.groupby(["product", "cty_name", "month"])[["cleared_value", "estimated_duty"]].sum()
    by_country = by_country[by_country.index.droplevel("month").isin(top)].reset_index()
    by_country["duty_rate_pct"] = 100 * by_country.estimated_duty / by_country.cleared_value.where(by_country.cleared_value > 0)
    by_country.round(3).to_csv(OUT / "duty_rate_by_country.csv", index=False)
    pick = ["2024-10-01", "2025-01-01", "2025-05-01", "2025-10-01", "2026-01-01", "2026-05-01", "2026-10-01"]
    print(by_product.pivot(index="product", columns="month", values="duty_rate_pct")[pick].round(1).to_string())
