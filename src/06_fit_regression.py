"""Part 1 of the analysis plan: what freight cost per kilogram goes with.

Author: Peter Thompson

Log of freight per kilogram on the log of value per kilogram (its effect can differ by method), the
log of weight, method, 6-digit code, country, calendar month, and year. Each line counts equally.
Uncertainty is grouped by product and by country (two-way clustering). That estimate can come out
too small or even negative, so each range uses the widest of the two-way, product, and country versions.
These are links, not causes.
"""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

from census_api import ROOT

OUT = ROOT / "data" / "processed" / "results"
CENTER = 5.0  # The air effect is read at $5 of value per kilogram.
T95 = {11: 2.201, 63: 1.998, 64: 1.998}  # t values for 95% ranges, by groups minus one


def dummies(values, base):
    cats = sorted(values.unique())
    cats.remove(base)
    return (values.to_numpy()[:, None] == np.array(cats)[None, :]).astype(float), [str(c) for c in cats]


def design(d, leave_out=()):
    lv = np.log(d.value / d.weight_kg / CENTER).to_numpy()
    air = (d.method == "Air").to_numpy(float)
    blocks = {
        "value": (np.column_stack([lv, lv * air]), ["log_value_per_kg", "log_value_per_kg_x_air"]),
        "weight": (np.log(d.weight_kg).to_numpy()[:, None], ["log_weight"]),
        "method": (air[:, None], ["air"]),
        "code": dummies(d.hs6, d.hs6.value_counts().idxmax()),
        "country": dummies(d.cty_code, d.cty_code.value_counts().idxmax()),
        "month": dummies(d.cal_month, 1),
        "year": dummies(d.year, 2019),
    }
    if "method" in leave_out:  # Without method, its interaction goes too.
        blocks["value"] = (lv[:, None], ["log_value_per_kg"])
    kept = {k: v for k, v in blocks.items() if k not in leave_out}
    x = np.column_stack([np.ones(len(d))] + [v[0] for v in kept.values()])
    names = ["intercept"] + [f"{k}:{n}" if k in ("code", "country", "month", "year") else n for k, v in kept.items() for n in v[1]]
    return x, names


def group_sums(x, e, codes):
    scores = x * e[:, None]
    order = np.argsort(codes, kind="stable")
    starts = np.flatnonzero(np.r_[True, np.diff(codes[order]) > 0])
    return np.add.reduceat(scores[order], starts, axis=0)


def fit(d, product_group="product", want_errors=True, leave_out=(), by_weight=False):
    y = np.log(d.charges / d.weight_kg).to_numpy()
    x, names = design(d, leave_out)
    if d.method.nunique() == 1:  # One method only: the air terms are not needed.
        keep = [i for i, n in enumerate(names) if n not in ("air", "log_value_per_kg_x_air")]
        x, names = x[:, keep], [names[i] for i in keep]
    if by_weight:
        w = np.sqrt(d.weight_kg / d.weight_kg.mean()).to_numpy()
        x, y = x * w[:, None], y * w
    x, names = x[:, np.abs(x).sum(axis=0) > 0], [n for n, z in zip(names, np.abs(x).sum(axis=0)) if z > 0]
    xtx = x.T @ x
    b = np.linalg.solve(xtx, x.T @ y)
    e = y - x @ b
    center = x[:, 0] * (x[:, 0] @ y) / (x[:, 0] @ x[:, 0])
    r2 = 1 - (e @ e) / ((y - center) @ (y - center))
    if not want_errors:
        return r2
    n, k = x.shape
    bread = np.linalg.inv(xtx)
    a = pd.factorize(d[product_group])[0]
    c = pd.factorize(d.cty_code)[0]
    both = pd.factorize(a.astype(np.int64) * 100000 + c)[0]
    v = []
    for codes in (a, c, both):
        g = codes.max() + 1
        s = group_sums(x, e, codes)
        v.append(bread @ ((g / (g - 1)) * ((n - 1) / (n - k)) * (s.T @ s)) @ bread)
    groups = min(a.max(), c.max()) + 1
    return dict(b=pd.Series(b, names), v=(v[0] + v[1] - v[2], v[0], v[1]), r2=r2, n=n, t=T95[groups - 1], groups=groups)


def combo(m, weights):
    w = pd.Series(0.0, m["b"].index)
    for k, val in weights.items():
        w[k] = val
    w = w.to_numpy()
    est, se = float(w @ m["b"].to_numpy()), float(np.sqrt(max(w @ v @ w for v in m["v"])))
    return est, est - m["t"] * se, est + m["t"] * se


def headline(m):
    if "air" not in m["b"]:
        terms = {"Change in Freight per Kg for 10% More Value per Kg": ("log_value_per_kg", 1.10),
                 "Change in Freight per Kg for Twice the Weight": ("log_weight", 2.0)}
        return {k: [100 * (f ** z - 1) for z in combo(m, {n: 1})] for k, (n, f) in terms.items()}
    at = lambda v: {"air": 1, "log_value_per_kg_x_air": np.log(v / CENTER)}
    out = {
        "Ocean: Change in Freight per Kg for 10% More Value per Kg": (combo(m, {"log_value_per_kg": 1}), 1.10),
        "Air: Change in Freight per Kg for 10% More Value per Kg": (combo(m, {"log_value_per_kg": 1, "log_value_per_kg_x_air": 1}), 1.10),
        "Change in Freight per Kg for Twice the Weight": (combo(m, {"log_weight": 1}), 2.0),
    }
    rows = {k: [100 * (f ** z - 1) for z in est] for k, (est, f) in out.items()}
    for v in (2, 5, 20):
        rows[f"Air Compared With Ocean at ${v} per Kg, Times"] = [np.exp(z) for z in combo(m, at(v))]
    return rows


lines = pd.read_csv(ROOT / "data" / "model" / "freight_lines.csv", dtype={"hs6": str, "cty_code": str})
lines["year"] = lines.month.str[:4].astype(int)
lines["cal_month"] = lines.month.str[5:7].astype(int)
usable = lines[(lines.weight_kg > 0) & (lines.charges > 0) & (lines.charges * 1000 >= lines.value)]
kept = usable[usable.status == "Kept"]


def cut(kg, value):
    return usable[(usable.weight_kg >= kg) & (usable.value >= value)]


runs = {  # The last four are extra checks that are not in the plan.
    "Main": (kept, "product"),
    "Without 2021 and 2022": (kept[~kept.year.isin([2021, 2022])], "product"),
    "Minimum 500 Kg and $5,000": (cut(500, 5000), "product"),
    "Minimum 5,000 Kg and $25,000": (cut(5000, 25000), "product"),
    "Without Charges Over Half of Value": (kept[kept.charges <= 0.5 * kept.value], "product"),
    "Uncertainty Grouped by 6-Digit Code": (kept, "hs6"),
    "Extra: Weighted by Kilograms": (kept, "product"),
    "Extra: Ocean Lines Only": (kept[kept.method == "Ocean"], "product"),
    "Extra: Air Lines Only": (kept[kept.method == "Air"], "product"),
    "Extra: Without Charges Under 0.5% of Value": (kept[kept.charges >= 0.005 * kept.value], "product"),
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        jobs = {n: pool.submit(fit, d, g, by_weight="Weighted" in n) for n, (d, g) in runs.items()}
        drops = {p: pool.submit(fit, kept, "product", False, (p,)) for p in ("value", "weight", "method", "code", "country", "month", "year")}
    models = {n: j.result() for n, j in jobs.items()}
    main = models["Main"]
    table = [[n, k, *v, m["n"], m["groups"], m["r2"]] for n, m in models.items() for k, v in headline(m).items()]
    results = pd.DataFrame(table, columns=["run", "measure", "estimate", "low_95", "high_95", "lines", "product_groups", "r_squared"])
    results.round(4).to_csv(OUT / "regression_headline.csv", index=False)

    effects = []
    for run in ("Main", "Extra: Ocean Lines Only", "Extra: Air Lines Only", "Extra: Weighted by Kilograms"):
        m = models[run]
        for name in [n for n in m["b"].index if n.startswith(("year:", "month:"))]:
            effects.append([run, *name.split(":")] + [100 * (np.exp(z) - 1) for z in combo(m, {name: 1})])
    effects = pd.DataFrame(effects, columns=["run", "kind", "period", "pct_difference", "low_95", "high_95"])
    effects.round(2).to_csv(OUT / "regression_time_effects.csv", index=False)

    parts = [[p, main["r2"], j.result()] for p, j in drops.items()]
    parts = pd.DataFrame(parts, columns=["left_out", "full_r_squared", "r_squared_without"])
    parts["lost"] = parts.full_r_squared - parts.r_squared_without
    parts.round(4).to_csv(OUT / "regression_what_matters.csv", index=False)

    print(results.drop(columns=["product_groups"]).round(2).to_string(index=False))
    print(effects.pivot_table(index=["kind", "period"], columns="run", values="pct_difference", sort=False).round(1).to_string())
    print(effects[effects.run == "Main"].round(1).to_string(index=False))
    print(parts.round(4).to_string(index=False))
