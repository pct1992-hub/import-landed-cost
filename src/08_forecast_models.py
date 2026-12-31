"""Part 2 of the analysis plan: the monthly series, two baselines, and the candidate regressions.

Author: Peter Thompson

A series is one 4-digit product, country, and method. Each forecast uses only months up to the latest
one released (the origin) and looks 1 to 12 months past it. A month counts when the series has at least
1,000 kilograms and $10,000 of value. Lines with charges of zero, or under 0.1% of value, are left out.
"""

import numpy as np
import pandas as pd

from census_api import ROOT

DATA, OUT = ROOT / "data" / "model", ROOT / "data" / "processed" / "results"
KEYS = ["product", "cty_name", "method"]
TEST_START = "2025-11-01"
MODELS = ["Last Three Months", "Same Month Last Year", "Part 1 Regression", "Part 1 Regression, Adjusted to Each Series",
          "Recent-Rate Regression", "Recent-Rate Regression, Weighted by Kilograms"]


def load_panel():
    """Series by month arrays of charges, weight, and value. Months below the minimum are left empty."""
    d = pd.read_csv(DATA / "freight_lines.csv", dtype={"hs6": str, "cty_code": str})
    d = d[(d.weight_kg > 0) & (d.charges > 0) & (d.charges * 1000 >= d.value)]
    g = d.groupby(KEYS + ["month"])[["charges", "weight_kg", "value"]].sum()
    g = g[(g.weight_kg >= 1000) & (g.value >= 10000)]
    months = pd.date_range("2017-01-01", "2026-10-01", freq="MS").strftime("%Y-%m-%d")
    wide = {c: g[c].unstack("month").reindex(columns=months) for c in g.columns}
    index = wide["charges"].index
    return {k: v.to_numpy(float) for k, v in wide.items()}, index, list(months)


def window_rate(p, last, length, top="charges"):
    """Weighted average over the months ending at the origin. Empty months are skipped."""
    a = slice(max(0, last - length + 1), last + 1)
    w = np.nansum(p["weight_kg"][:, a], axis=1)
    return np.where(w > 0, np.nansum(p[top][:, a], axis=1) / np.where(w > 0, w, 1), np.nan)


def features(p, last, h):
    """What is known at the origin for a target h months later."""
    r3, r12 = window_rate(p, last, 3), window_rate(p, last, 12)
    r24 = window_rate(p, last, 24)
    r12 = np.where(np.isnan(r12), r24, r12)
    r3 = np.where(np.isnan(r3), r12, r3)
    t = last + h - 12
    with np.errstate(invalid="ignore"):
        ly = p["charges"][:, t] / p["weight_kg"][:, t] if t >= 0 else np.full(len(r3), np.nan)
    ly = np.where(np.isnan(ly), r12, ly)
    a = slice(max(0, last - 23), last + 1)
    kg = np.nansum(p["weight_kg"][:, a], axis=1) / np.maximum(1, np.sum(~np.isnan(p["weight_kg"][:, a]), axis=1))
    active = np.sum(~np.isnan(p["weight_kg"][:, a]), axis=1) >= 12
    return dict(r3=r3, r12=r12, ly=ly, value=window_rate(p, last, 24, "value"), kg=kg, active=active)


def one_hot(codes, n):
    return np.eye(n)[codes][:, 1:]


def recent_x(f, index, month_of_year, rows):
    prod = index.get_level_values("product").factorize(sort=True)[0]
    air = (index.get_level_values("method") == "Air").astype(int)
    group = prod * 2 + air
    ln = lambda z: np.log(z[rows])
    lr3, lr12, lly = ln(f["r3"]), ln(f["r12"]), ln(f["ly"])
    a = air[rows]
    return np.column_stack([lr3, lr12, lly, lr3 * a, lr12 * a, lly * a, ln(f["value"]), ln(f["kg"]),
                            np.eye(24)[group[rows]], np.repeat(one_hot(np.array([month_of_year]), 12), len(rows), 0)])


def solve(x, y, w=None):
    if w is not None:
        s = np.sqrt(w / w.mean())
        x, y = x * s[:, None], y * s
    a = x.T @ x
    return np.linalg.solve(a + 1e-6 * np.trace(a) / len(a) * np.eye(len(a)), x.T @ y)


def part1_fit(p, index, months, last):
    """The Part 1 regression at the 4-digit level, on months up to the origin."""
    i, t = np.nonzero(~np.isnan(p["weight_kg"][:, :last + 1]))
    c, w, v = (p[k][i, t] for k in ("charges", "weight_kg", "value"))
    prod = index.get_level_values("product").factorize(sort=True)[0]
    cty = index.get_level_values("cty_name").factorize(sort=True)[0]
    air = (index.get_level_values("method") == "Air").astype(float)
    year = np.array([int(m[:4]) - 2017 for m in months])
    moy = np.array([int(m[5:7]) - 1 for m in months])
    ny = year[last] + 1

    def x(i, lv, lw, mo, yr):
        out = np.zeros((len(i), 4 + 12 + cty.max() + 1 + 12 + ny))
        n = np.arange(len(i))
        out[:, 0], out[:, 1], out[:, 2], out[:, 3] = lv, lv * air[i], lw, air[i]
        for offset, codes in ((4, prod[i]), (16, cty[i]), (17 + cty.max(), mo), (29 + cty.max(), yr)):
            out[n, offset + codes] = 1
        return out

    y = np.log(c / w)
    xx = x(i, np.log(v / w), np.log(w), moy[t], year[t])
    b = solve(xx, y)
    e = np.full(p["weight_kg"].shape, np.nan)
    e[i, t] = y - xx @ b
    return x, b, e, ny - 1


def train_recent(p, index, months, last, h, start=12):
    """Pairs of past origins and targets that were both released by the origin."""
    xs, ys, ws = [], [], []
    for o in range(start, last - h + 1):
        f = features(p, o, h)
        t = o + h
        rows = np.flatnonzero(f["active"] & ~np.isnan(p["weight_kg"][:, t]))
        if o < 23:  # Early origins have under 24 months behind them, so ask for 12 of what exists.
            rows = np.flatnonzero((np.sum(~np.isnan(p["weight_kg"][:, :o + 1]), axis=1) >= min(12, o + 1)) & ~np.isnan(p["weight_kg"][:, t]))
        xs.append(recent_x(f, index, int(months[t][5:7]) - 1, rows))
        ys.append(np.log(p["charges"][rows, t] / p["weight_kg"][rows, t]))
        ws.append(p["weight_kg"][rows, t])
    return np.vstack(xs), np.concatenate(ys), np.concatenate(ws)


def forecast(p, index, months, last, horizons=range(1, 13), which=MODELS):
    """Forecasts from one origin for every series that qualifies there."""
    out = []
    if any(m.startswith("Part 1") for m in which):
        x1, b1, e1, yr = part1_fit(p, index, months, last)
        with np.errstate(invalid="ignore"):
            recent = e1[:, max(0, last - 2):last + 1]
            year_back = e1[:, max(0, last - 11):last + 1]
            count = lambda z: np.sum(~np.isnan(z), axis=1)
            avg = lambda z: np.where(count(z) > 0, np.nansum(z, axis=1) / np.maximum(1, count(z)), np.nan)
            adjust = np.where(np.isnan(avg(recent)), np.nan_to_num(avg(year_back)), avg(recent))
    for h in horizons:
        f = features(p, last, h)
        rows = np.flatnonzero(f["active"])
        moy = (int(months[last][5:7]) - 1 + h) % 12
        block = index[rows].to_frame(index=False)
        block["origin"], block["h"], block["row"], block["kg_24"] = last, h, rows, f["kg"][rows]
        block["Last Three Months"], block["Same Month Last Year"] = f["r3"][rows], f["ly"][rows]
        if any(m.startswith("Part 1") for m in which):
            x = x1(rows, np.log(f["value"][rows]), np.log(f["kg"][rows]), np.full(len(rows), moy), np.full(len(rows), yr))
            block["Part 1 Regression"] = np.exp(x @ b1)
            block["Part 1 Regression, Adjusted to Each Series"] = np.exp(x @ b1 + adjust[rows])
        if any(m.startswith("Recent-Rate") for m in which):
            xt, yt, wt = train_recent(p, index, months, last, h)
            x = recent_x(f, index, moy, rows)
            block["Recent-Rate Regression"] = np.exp(x @ solve(xt, yt))
            block["Recent-Rate Regression, Weighted by Kilograms"] = np.exp(x @ solve(xt, yt, wt))
        out.append(block)
    return pd.concat(out, ignore_index=True)


def add_actuals(d, p, months, last_target):
    """Attach what happened. Months where the series fell below the minimum size are not scored."""
    d = d[d.origin + d.h <= last_target].copy()
    t = (d.origin + d.h).to_numpy()
    d["target"] = [months[i] for i in t]
    d["kg"] = p["weight_kg"][d.row.to_numpy(), t]
    d["actual"] = p["charges"][d.row.to_numpy(), t] / d.kg
    return d[d.kg.notna()]


def scores(d, models, by):
    """Average absolute error in dollars per kilogram, weighted by kilograms, and the median percent error."""
    rows = []
    for key, g in d.groupby(by):
        for m in models:
            e = (g[m] - g.actual).abs()
            rows.append([*(key if isinstance(key, tuple) else (key,)), m, (e * g.kg).sum() / g.kg.sum(), 100 * (e / g.actual).median(), len(g)])
    return pd.DataFrame(rows, columns=[*by, "model", "error_per_kg", "median_pct_error", "forecasts"])
