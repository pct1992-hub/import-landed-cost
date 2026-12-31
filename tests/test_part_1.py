"""Checks on the Part 1 code. Run with: py tests/test_part_1.py

Author: Peter Thompson
"""

import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
reg = importlib.import_module("06_fit_regression")
bri = importlib.import_module("07_landed_cost_bridge")
sample = reg.kept.sample(8000, random_state=1).reset_index(drop=True)


def test_estimates_match_least_squares():
    m = reg.fit(sample)
    x, names = reg.design(sample)
    b = np.linalg.lstsq(x, np.log(sample.charges / sample.weight_kg).to_numpy(), rcond=None)[0]
    assert np.allclose(pd.Series(b, names)[m["b"].index], m["b"], atol=1e-6)


def test_grouped_uncertainty_matches_a_plain_loop():
    m = reg.fit(sample)
    x, _ = reg.design(sample)
    y = np.log(sample.charges / sample.weight_kg).to_numpy()
    bread = np.linalg.inv(x.T @ x)
    e = y - x @ (bread @ x.T @ y)
    n, k = x.shape
    for column, mine in (("product", m["v"][1]), ("cty_code", m["v"][2])):
        meat, groups = np.zeros((k, k)), sample[column].unique()
        for g in groups:
            i = (sample[column] == g).to_numpy()
            s = x[i].T @ e[i]
            meat += np.outer(s, s)
        v = bread @ meat @ bread * len(groups) / (len(groups) - 1) * (n - 1) / (n - k)
        assert np.allclose(np.diag(v), np.diag(mine), rtol=1e-6)


def test_known_effects_are_recovered():
    d, rng = sample.copy(), np.random.default_rng(2)
    air = d.method == "Air"
    log_rate = -2 + (0.4 + 0.1 * air) * np.log(d.value / d.weight_kg / reg.CENTER) - 0.05 * np.log(d.weight_kg) + 1.2 * air
    d["charges"] = np.exp(log_rate + rng.normal(0, 0.05, len(d))) * d.weight_kg
    b = reg.fit(d)["b"]
    truth = {"log_value_per_kg": 0.4, "log_value_per_kg_x_air": 0.1, "log_weight": -0.05, "air": 1.2}
    assert all(abs(b[k] - v) < 0.02 for k, v in truth.items()), b[list(truth)]


def test_bridge_starts_and_ends_at_the_plain_totals():
    for _, y0, y1, last in bri.PAIRS:
        for p in bri.lines["product"].unique():
            r = bri.bridge(p, y0, y1, last)
            for year, total, duty in ((y0, r[0], r[8]), (y1, r[5], r[9])):
                d = bri.lines[(bri.lines["product"] == p) & (bri.lines.year == year) & (bri.lines.m <= last)]
                assert np.isclose((d.value.sum() + d.charges.sum()) / d.weight_kg.sum() + duty, total)


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("pass", name)
