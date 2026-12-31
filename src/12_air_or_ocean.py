"""Part 3, question 1: how valuable must a product be per kilogram before air makes sense?

Author: Peter Thompson

Ocean freight starts from each product's own average over the latest 12 months. The Part 1 regression
then says how freight moves with value, and how air compares with ocean at the same value, product
code, country, weight, and period. Air makes sense on cost when the extra freight is no more than the
cost of holding the goods for the extra days at sea. The days and the yearly holding cost are examples.
"""

import importlib

import numpy as np
import pandas as pd

reg = importlib.import_module("06_fit_regression")
FIRST, LAST = "2025-11-01", "2026-10-01"
DAYS_OCEAN, DAYS_AIR, HOLDING = 30, 5, 0.20  # Examples from the plan, not findings.
TERMS = ["log_value_per_kg", "air", "log_value_per_kg_x_air"]
GRID = np.geomspace(0.5, 20000, 4000)


def extra_freight(v, start_value, start_freight, b):
    """Extra air freight per kilogram at value v. b holds the ocean slope, the air gap at $5, and its slope."""
    ocean = start_freight * (v / start_value) ** b[..., 0:1]
    return ocean * (np.exp(b[..., 1:2] + b[..., 2:3] * np.log(v / reg.CENTER)) - 1)


def break_even(start_value, start_freight, b, days=DAYS_OCEAN - DAYS_AIR, holding=HOLDING):
    """The lowest value per kilogram where holding cost saved covers the extra freight from there up."""
    b = np.atleast_2d(b)
    short = extra_freight(GRID, start_value, start_freight, b) > GRID * holding * days / 365
    last_short = short.shape[1] - 1 - np.argmax(short[:, ::-1], axis=1)
    out = np.where(short.any(axis=1), GRID[np.minimum(last_short + 1, len(GRID) - 1)], GRID[0])
    return np.where(last_short + 1 >= len(GRID), np.inf, out)


def draws(m, n=2000, seed=0):
    """Random versions of the three coefficients, for the product-grouped and country-grouped uncertainty."""
    rng, at = np.random.default_rng(seed), [m["b"].index.get_loc(t) for t in TERMS]
    df, est = m["groups"] - 1, m["b"][TERMS].to_numpy()
    return [est + rng.multivariate_normal(np.zeros(3), v[np.ix_(at, at)], n) / np.sqrt(rng.chisquare(df, n) / df)[:, None] for v in m["v"][1:]]


def starting_points():
    r = reg.kept[(reg.kept.month >= FIRST) & (reg.kept.month <= LAST)]
    g = r.groupby(["product", "method"])[["value", "weight_kg", "charges"]].sum()
    g["value_per_kg"], g["freight_per_kg"] = g.value / g.weight_kg, g.charges / g.weight_kg
    return r, g


if __name__ == "__main__":
    k = reg.kept
    m = reg.fit(k)
    b = m["b"][TERMS].to_numpy()
    checks = {"Without Charges Over Half of Value": reg.fit(k[k.charges <= 0.5 * k.value])["b"][TERMS].to_numpy(),
              "Only Goods Worth $20 or More per Kg": reg.fit(k[k.value >= 20 * k.weight_kg])["b"][TERMS].to_numpy()}
    samples = draws(m)
    recent, g = starting_points()
    rows, grid = [], []
    for p in sorted(recent["product"].unique()):
        o, a = g.loc[(p, "Ocean")], g.loc[(p, "Air")]
        start = (o.value_per_kg, o.freight_per_kg)
        be = break_even(*start, b)[0]
        lows, highs = zip(*[np.percentile(break_even(*start, s), [2.5, 97.5]) for s in samples])
        extra = extra_freight(np.array([o.value_per_kg]), *start, b)[0]
        saved = o.value_per_kg * HOLDING * (DAYS_OCEAN - DAYS_AIR) / 365
        x = recent[recent["product"] == p]
        above = x.value >= be * x.weight_kg
        rows.append([p, o.value_per_kg, a.value_per_kg, o.freight_per_kg, extra, saved, be, min(lows), max(highs),
                     *[break_even(*start, c)[0] for c in checks.values()],
                     100 * x.value[above].sum() / x.value.sum(), 100 * x.value[above & (x.method == "Air")].sum() / x.value[x.method == "Air"].sum(),
                     x.value[x.method == "Air"].sum()])
        for days in (15, 25, 35, 45):
            for h in (0.10, 0.20, 0.30, 0.40):
                grid.append([p, days, 100 * h, break_even(*start, b, days, h)[0]])
    t = pd.DataFrame(rows, columns=["product", "ocean_value_per_kg", "air_value_per_kg", "ocean_freight_per_kg", "extra_air_freight_at_ocean_value",
                                    "holding_cost_saved_at_ocean_value", "break_even_value_per_kg", "low_95", "high_95", "check_without_charges_over_half",
                                    "check_goods_worth_20_or_more", "pct_of_value_above", "pct_of_air_value_above", "air_value"])
    t.round(4).to_csv(reg.OUT / "air_break_even.csv", index=False)
    pd.DataFrame(grid, columns=["product", "extra_days_at_sea", "holding_cost_pct_a_year", "break_even_value_per_kg"]).round(2).to_csv(reg.OUT / "air_break_even_inputs.csv", index=False)
    print(t.round(2).to_string(index=False))
    print(pd.DataFrame(grid, columns=["p", "d", "h", "v"]).query("p in ['Beauty and Skin Care', 'Coffee']").pivot(index=["p", "d"], columns="h", values="v").round(0).to_string())
    above = recent.value >= recent.weight_kg * recent["product"].map(t.set_index("product").break_even_value_per_kg)
    air = recent.method == "Air"
    print("share of all value above its break-even:", round(100 * recent.value[above].sum() / recent.value.sum(), 2), "| of air value:", round(100 * recent.value[above & air].sum() / recent.value[air].sum(), 2))
    print({n: np.round(c, 3) for n, c in {"main": b, **checks}.items()})
