"""Checks on the Part 2 code. Run with: py tests/test_part_2.py

Author: Peter Thompson
"""

import importlib
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
fm = importlib.import_module("08_forecast_models")
p, index, months = fm.load_panel()


def test_forecasts_cannot_see_later_months():
    last = months.index("2024-06-01")
    before = fm.forecast(p, index, months, last, horizons=[1, 7, 12])
    changed = {k: v.copy() for k, v in p.items()}
    for v in changed.values():
        v[:, last + 1:] = np.random.default_rng(0).uniform(1, 1e6, v[:, last + 1:].shape)
    after = fm.forecast(changed, index, months, last, horizons=[1, 7, 12])
    assert len(before) == len(after) and np.array_equal(before[fm.MODELS], after[fm.MODELS])


def test_baselines_match_a_hand_calculation():
    last = months.index("2025-06-01")
    d = fm.forecast(p, index, months, last, horizons=[3], which=[]).set_index(fm.KEYS)
    i = index.get_loc(("Wine", "FRANCE", "Ocean"))
    c, w = p["charges"][i], p["weight_kg"][i]
    row = d.loc[("Wine", "FRANCE", "Ocean")]
    assert np.isclose(row["Last Three Months"], c[last - 2:last + 1].sum() / w[last - 2:last + 1].sum())
    sept = months.index("2024-09-01")
    assert np.isclose(row["Same Month Last Year"], c[sept] / w[sept])


def test_series_count_matches_the_plan():
    active = fm.features(p, len(months) - 1, 1)["active"]
    air = index.get_level_values("method") == "Air"
    assert (active & air).sum() == 136 and (active & ~air).sum() == 660


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("pass", name)
