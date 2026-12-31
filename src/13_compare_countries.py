"""Part 3, question 2: how does landed cost compare between supplier countries for the same 6-digit code?

Author: Peter Thompson

Ocean only. Price and freight are the latest 12 months. The duty rate is the latest 3 months, because
rates changed in July 2026. Each country is compared with the largest supplier of the code. Price gaps can
reflect quality or product type, so freight and duty are also compared at the largest supplier's price.
Rules set before looking at results: at least 6 of 12 months at the minimum size, and to be worth a look, an
alternative needs 5% or more of the code's weight, a landed cost at least 5% lower, lower in at least three
quarters of 6 or more shared months, and lower freight and duty at the same price. Canada is never ranked,
because its duties and import bans changed up to the last month of the data.
"""

import pandas as pd

from census_api import ROOT

DATA, OUT = ROOT / "data" / "model", ROOT / "data" / "processed" / "results"
FIRST, DUTY_FIRST, LAST = "2025-11-01", "2026-08-01", "2026-10-01"
KEYS = ["product", "hs6", "cty_name"]


def supplier_costs():
    f = pd.read_csv(DATA / "freight_lines.csv", dtype={"hs6": str, "cty_code": str})
    f = f[(f.status == "Kept") & (f.method == "Ocean") & (f.month >= FIRST) & (f.month <= LAST)]
    d = pd.read_csv(DATA / "duty_lines.csv", dtype={"hs6": str, "cty_code": str})
    d = d[(d.month >= DUTY_FIRST) & (d.month <= LAST)].groupby(KEYS)[["cleared_value", "estimated_duty"]].sum()
    c = f.groupby(KEYS).agg(months=("month", "nunique"), value=("value", "sum"), weight_kg=("weight_kg", "sum"), charges=("charges", "sum"))
    c["weight_share"] = c.weight_kg / c.groupby(["product", "hs6"]).weight_kg.transform("sum")
    c = c.join(d[d.cleared_value >= 10000], how="inner")
    c = c[c.months >= 6].copy()
    c["price"], c["freight"] = c.value / c.weight_kg, c.charges / c.weight_kg
    c["duty_rate"] = c.estimated_duty / c.cleared_value
    c["duty"] = c.price * c.duty_rate
    c["landed_cost"] = c.price + c.freight + c.duty
    return f, c


def compare(f, c):
    monthly = f.groupby(KEYS + ["month"])[["value", "weight_kg", "charges"]].sum()
    monthly = (monthly.value / monthly.weight_kg).rename("p").to_frame().assign(f=monthly.charges / monthly.weight_kg)
    out = []
    for (product, code), g in c.groupby(["product", "hs6"]):
        g = g.droplevel(["product", "hs6"])
        main = g.weight_kg.idxmax()
        m = g.loc[main]
        cost = lambda n: (lambda z: z.p * (1 + g.duty_rate[n]) + z.f)(monthly.loc[(product, code, n)])
        base = cost(main)
        for n, r in g.iterrows():
            both = pd.concat([cost(n), base], axis=1, join="inner")
            same_price = (r.freight + r.duty_rate * m.price) - (m.freight + m.duty_rate * m.price)
            out.append([product, code, n, main, r.months, r.weight_share, r.value, r.price, r.freight, 100 * r.duty_rate, r.duty, r.landed_cost,
                        r.landed_cost - m.landed_cost, 100 * (r.landed_cost / m.landed_cost - 1), same_price, 100 * same_price / m.landed_cost, len(both), (both.iloc[:, 0] < both.iloc[:, 1]).mean()])
    t = pd.DataFrame(out, columns=["product", "code", "country", "largest_supplier", "months", "weight_share", "value", "price", "freight", "duty_rate_pct", "duty",
                                   "landed_cost", "landed_cost_gap", "landed_cost_gap_pct", "freight_and_duty_gap_at_same_price", "freight_and_duty_gap_pct", "shared_months", "share_of_months_lower"])
    canada = (t.country == "CANADA") | (t.largest_supplier == "CANADA")
    t["worth_a_look"] = ((t.weight_share >= 0.05) & (t.landed_cost_gap_pct <= -5) & (t.shared_months >= 6) & (t.share_of_months_lower >= 0.75)
                         & (t.freight_and_duty_gap_at_same_price < 0) & ~canada & (t.country != t.largest_supplier))
    t["notice"] = canada.map({True: "Canada's duties and import bans changed up to October 30, 2026. Not ranked", False: ""})
    return t


if __name__ == "__main__":
    f, c = supplier_costs()
    t = compare(f, c)
    t.round(5).to_csv(OUT / "country_comparison.csv", index=False)
    alt = t[(t.country != t.largest_supplier) & (t.notice == "")]
    print((t.notice != "").sum(), "Canadian rows not ranked;", len(t), "supplier rows,", t.code.nunique(), "codes,", len(alt), "alternatives compared,", (alt.weight_share >= .05).sum(), "with 5% or more of the weight")
    w = t[t.worth_a_look].sort_values("value", ascending=False)
    print("worth a look:", len(w), "in", w.code.nunique(), "codes")
    print(w[["product", "code", "country", "largest_supplier", "weight_share", "price", "freight", "duty_rate_pct", "landed_cost", "landed_cost_gap_pct", "freight_and_duty_gap_at_same_price", "share_of_months_lower"]].round(3).to_string(index=False))
    big = alt[alt.weight_share >= .05]
    print("of the 5%+ alternatives: lower landed cost", (big.landed_cost_gap < 0).sum(), "| lower freight and duty at the same price", (big.freight_and_duty_gap_at_same_price < 0).sum())
    part = big.assign(price_gap=big.landed_cost_gap - big.freight_and_duty_gap_at_same_price)
    print("price is the larger part of the gap in", ((part.price_gap.abs()) > part.freight_and_duty_gap_at_same_price.abs()).sum(), "of", len(part))
