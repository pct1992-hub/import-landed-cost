"""Checks on the dashboard files against the database and the published results. Run with: py tests/test_dashboard.py

Author: Peter Thompson
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data" / "processed"
read = lambda name: pd.read_csv(DATA / f"{name}.csv", keep_default_na=False, na_values=[""])


def test_monthly_totals_match_the_database():
    m = read("monthly")
    mine = m.groupby([m.month.str[:4].astype(int).rename("year"), "method"])[["value", "weight_kg", "charges"]].sum()
    theirs = read("checks/model_totals").set_index(["year", "method"])[["value", "weight_kg", "charges"]].sort_index()
    assert len(mine) == 20 and (mine == theirs).all().all()


def test_duty_matches_the_published_rates():
    d = read("duty")
    mine = d.groupby(["product", "month"])[["cleared_value", "estimated_duty"]].sum()
    theirs = read("results/duty_rate_by_product").set_index(["product", "month"])[["cleared_value", "estimated_duty"]]
    assert len(theirs) == 408 and (mine.loc[theirs.index] == theirs).all().all()


def test_bridge_adds_up_and_matches_the_findings():
    b = read("bridge")
    w = b.pivot(index=["product", "from_year", "to_year"], columns="part", values="amount_per_kg")
    parts = ["Product Price", "Freight", "Estimated Duty", "Country Mix"]
    assert len(w) == 540 and np.allclose(w["Starting Landed Cost"] + w[parts].sum(axis=1), w["Ending Landed Cost"], atol=3e-4)
    mix, end = (b[b.part == p].set_index(["product", "from_year", "to_year"]) for p in ("Country Mix", "Ending Landed Cost"))
    assert np.allclose(mix.bar_stop, end.bar_stop, atol=3e-4)
    published = read("results/landed_cost_bridge")
    published = published[published.periods == "2019 to 2022"].set_index("product")
    mine = w.xs((2019, 2022), level=("from_year", "to_year"))
    for theirs, part in (("start", "Starting Landed Cost"), ("price", "Product Price"), ("freight", "Freight"), ("duty", "Estimated Duty"), ("country_mix", "Country Mix"), ("end", "Ending Landed Cost")):
        assert np.allclose(mine[part], published.loc[mine.index, theirs], atol=1e-4), part


def test_forecast_and_backtest_match_the_published_scores():
    f = read("forecast")
    assert len(f) == 9180 and ((f.lower_80 < f.estimate) & (f.estimate < f.upper_80)).all() and f.month.min() == "2026-11-01" and f.month.max() == "2027-10-01"
    winners = json.loads((DATA / "results" / "forecast_winner.json").read_text(encoding="utf-8"))
    scores = read("results/forecast_test").set_index(["method", "model"])
    for method, g in read("backtest").groupby("method"):
        s = scores.loc[(method, winners[method])]
        assert len(g) == s.forecasts
        assert np.isclose((g.error.abs() * g.weight_kg).sum() / g.weight_kg.sum(), s.error_per_kg, atol=1e-4)
        assert np.isclose(100 * (g.error.abs() / g.actual).median(), s.median_pct_error, atol=0.02)


def test_break_even_line_crosses_where_the_findings_say():
    published = read("results/air_break_even").set_index("product").break_even_value_per_kg
    for p, g in read("break_even_line").groupby("product"):
        ok = g[g.air_freight_per_kg <= g.break_even_freight_per_kg].value_per_kg.min()
        before = g[g.value_per_kg < ok].value_per_kg.max()
        assert before < published[p] * 1.003 and published[p] <= ok * 1.003, p


def test_every_country_has_a_name_and_a_map_code():
    c = read("countries")
    assert len(c) == 214 and c.country.is_unique and (c.iso2.str.len() == 2).all()
    for name in ("monthly", "duty", "forecast"):
        assert set(read(name).country) <= set(c.country) and read(name).country_code.notna().all()


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("pass", name)
