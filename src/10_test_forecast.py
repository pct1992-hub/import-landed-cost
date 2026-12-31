"""Part 2, step 2: score the test year, apply the winning rule, and check the 80% ranges.

Author: Peter Thompson

The model for each method, the rule, and the range method were saved in forecast_choice.json first.
Forecasts are made from every month from October 2025 to September 2026.

This ran twice on December 31, 2026. The first run is saved in forecast_test_first_run.csv. The second
followed a data correction (charges under 0.1% of value). The models and the rule did not change.
"""

import importlib
import json
import sys

import pandas as pd

fm = importlib.import_module("08_forecast_models")
ch = importlib.import_module("09_choose_forecast")
RESULT = fm.OUT / "forecast_test.csv"

if RESULT.exists() and "--again" not in sys.argv:
    sys.exit("The test year has already been opened. Add --again only to reproduce the result or after a logged data correction.")

choice = json.loads((fm.OUT / "forecast_choice.json").read_text(encoding="utf-8"))
models = choice["baselines"] + sorted(set(choice["candidate"].values()))
p, index, months = fm.load_panel()
end, first = months.index("2026-10-01"), months.index("2025-10-01")
d = pd.concat([fm.forecast(p, index, months, o, range(1, end - o + 1), models) for o in range(first, end)], ignore_index=True)
d = ch.prepare(fm.add_actuals(d, p, months, end))
assert d.target.min() >= fm.TEST_START
d.to_pickle(fm.DATA / "test_forecasts.pkl")

s = fm.scores(d, models, ["method"])
past = pd.read_pickle(fm.DATA / "selection_forecasts.pkl")
past = past[past.target >= "2024-11-01"]
rows, winners = [], {}
for method, g in s.groupby("method"):
    err = g.set_index("model").error_per_kg
    base = err[choice["baselines"]].idxmin()
    cand = choice["candidate"][method]
    gain = 100 * (1 - err[cand] / err[base])
    winners[method] = cand if gain >= choice["must_beat_better_baseline_by_pct"] else base
    for m in choice["baselines"] + [cand]:
        x = d[d.method == method]
        inside = ch.coverage(x, ch.range_table(past, m), m)
        row = g.set_index("model").loc[m]
        role = "candidate" if m == cand else "better baseline" if m == base else "other baseline"
        rows.append([method, m, role, m == winners[method], row.error_per_kg, row.median_pct_error, 100 * inside.mean(), len(x), gain if m == cand else None])
out = pd.DataFrame(rows, columns=["method", "model", "role", "used", "error_per_kg", "median_pct_error", "pct_inside_80_range", "forecasts", "pct_better_than_baseline"])
out.round(4).to_csv(RESULT, index=False)
ahead = fm.scores(d, models, ["method", "h"])
ahead.round(5).to_csv(fm.OUT / "forecast_test_by_months_ahead.csv", index=False)
by_product = fm.scores(d, models, ["method", "product"])
by_product.round(5).to_csv(fm.OUT / "forecast_test_by_product.csv", index=False)
(fm.OUT / "forecast_winner.json").write_text(json.dumps(winners, indent=2) + "\n", encoding="utf-8")
print(out.round(4).to_string(index=False))
print(ahead.pivot(index="h", columns=["method", "model"], values="error_per_kg").round(4).to_string())
