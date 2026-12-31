"""Checks on the Part 3 code. Run with: py tests/test_part_3.py

Author: Peter Thompson
"""

import importlib
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
air = importlib.import_module("12_air_or_ocean")
con = importlib.import_module("13_compare_countries")
bud = importlib.import_module("14_budget_ranges")


def test_break_even_matches_a_hand_calculation():
    # Flat ocean freight of $0.20 and air always 3 times ocean: extra freight is $0.40 at any value.
    v = air.break_even(5, 0.20, [0.0, np.log(3), 0.0], days=25, holding=0.20)[0]
    assert np.isclose(v, 0.40 / (0.20 * 25 / 365), rtol=0.005)


def test_break_even_falls_when_waiting_costs_more():
    b = [0.39, 1.19, 0.02]
    v = [air.break_even(8, 0.21, b, d, h)[0] for d, h in ((15, 0.1), (25, 0.1), (25, 0.2), (45, 0.4))]
    assert v == sorted(v, reverse=True) and len(set(v)) == 4


def test_country_costs_match_a_hand_calculation():
    f, c = con.supplier_costs()
    t = con.compare(f, c).set_index(["code", "country"])
    x = f[(f.hs6 == "1509V") & (f.cty_name == "TUNISIA")]
    r = t.loc[("1509V", "TUNISIA")]
    price = x.value.sum() / x.weight_kg.sum()
    assert np.isclose(r.landed_cost, price * (1 + r.duty_rate_pct / 100) + x.charges.sum() / x.weight_kg.sum())
    main = t[t.index.get_level_values("country") == t.largest_supplier]
    assert np.allclose(main[["landed_cost_gap", "freight_and_duty_gap_at_same_price"]], 0) and not main.worth_a_look.any()
    assert not t[t.index.get_level_values("country") == "CANADA"].worth_a_look.any()


def test_budgets_cannot_see_later_months():
    real, origin = bud.fm.load_panel, "2024-06-01"
    before = bud.yearly(origin)
    p, index, months = real()
    last = months.index(origin)
    p = {k: v.copy() for k, v in p.items()}
    for v in p.values():
        v[:, last + 1:] = np.random.default_rng(0).uniform(1, 1e6, v[:, last + 1:].shape)
    bud.fm.load_panel = lambda: (p, index, months)
    try:
        after = bud.yearly(origin)
    finally:
        bud.fm.load_panel = real
    assert np.array_equal(before.forecast, after.forecast) and not np.allclose(before.actual, after.actual)


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("pass", name)
