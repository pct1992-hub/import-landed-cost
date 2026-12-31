"""Build the freight and duty lines the models use, then check them against the database.

Author: Peter Thompson

The rules are the same as sql/06_build_clean_tables.sql: one row per 6-digit code, country, month,
and method. The four virgin olive oil codes are joined, because they changed in 2022.
"""

import pandas as pd

from census_api import ROOT

OUT = ROOT / "data" / "model"
CHECKS = ROOT / "data" / "processed" / "checks"
PRODUCTS = {
    "0901": "Coffee", "1509": "Olive Oil", "0406": "Cheese", "1902": "Pasta", "1806": "Chocolate",
    "1704": "Sugar Candy and Gum", "2204": "Wine", "2208": "Spirits", "2009": "Juice",
    "2202": "Soft Drinks and Other", "3304": "Beauty and Skin Care", "3401": "Soap and Body Wash",
}
MIN_KG, MIN_VALUE = 1000, 10000
KEYS = ["product", "hs4", "hs6", "cty_code", "cty_name", "month"]

raw = pd.read_csv(ROOT / "data" / "load" / "detail.csv", dtype={"i_commodity": str, "cty_code": str, "source_file": str})
raw["hs4"] = raw.i_commodity.str[:4]
raw["product"] = raw.hs4.map(PRODUCTS)
raw["hs6"] = raw.i_commodity.where(~raw.i_commodity.isin(["150910", "150920", "150930", "150940"]), "1509V")
raw["month"] = raw.time + "-01"

parts = []
for method, prefix in (("Air", "air"), ("Ocean", "ves")):
    m = raw[raw[f"{prefix}_val_mo"] > 0]
    g = m.groupby(KEYS)[[f"{prefix}_val_mo", f"{prefix}_wgt_mo", f"{prefix}_cha_mo"]].sum().reset_index()
    g.columns = KEYS + ["value", "weight_kg", "charges"]
    parts.append(g.assign(method=method))
lines = pd.concat(parts, ignore_index=True)
lines["status"] = "Kept"
lines.loc[(lines.weight_kg < MIN_KG) | (lines.value < MIN_VALUE), "status"] = "Below minimum size"
lines.loc[lines.charges * 1000 < lines.value, "status"] = "Placeholder charges"  # Under 0.1% of value
lines.loc[lines.charges == 0, "status"] = "Charges reported as zero"
lines.loc[lines.weight_kg == 0, "status"] = "Missing weight"

duty = raw.groupby(KEYS)[["gen_val_mo", "con_val_mo", "cal_dut_mo"]].sum().reset_index()
duty.columns = KEYS + ["arrived_value", "cleared_value", "estimated_duty"]
duty = duty[duty[["arrived_value", "cleared_value", "estimated_duty"]].sum(axis=1) > 0]

# The database saved these totals when file 12 ran in pgAdmin. Every number must match exactly.
mine = lines.groupby(["method", "status"]).agg(
    lines=("value", "size"), value=("value", "sum"), weight_kg=("weight_kg", "sum"))
theirs = pd.read_csv(CHECKS / "trap_08_missing.csv").set_index(["method", "status"]).sort_index()
assert (mine.sort_index()[theirs.columns] == theirs).all().all(), "Python and the database disagree"

OUT.mkdir(parents=True, exist_ok=True)
lines.to_csv(OUT / "freight_lines.csv", index=False)
duty.to_csv(OUT / "duty_lines.csv", index=False)
print(theirs.to_string())
print(f"Matches the database on all {len(theirs)} groups. {len(lines):,} freight lines and {len(duty):,} duty lines saved.")
