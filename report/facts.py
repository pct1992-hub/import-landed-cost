"""Numbers used in the report, read from the saved results. Author: Peter Thompson"""
from pathlib import Path

import pandas as pd
from IPython.display import Markdown

ROOT = Path(__file__).resolve().parents[1]
P, R = ROOT / "data" / "processed", ROOT / "data" / "processed" / "results"
CODES = {"Beauty and Skin Care": "3304", "Cheese": "0406", "Chocolate": "1806", "Coffee": "0901", "Juice": "2009", "Olive Oil": "1509", "Pasta": "1902",
         "Soap and Body Wash": "3401", "Soft Drinks and Other": "2202", "Spirits": "2208", "Sugar Candy and Gum": "1704", "Wine": "2204"}
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def read(name, folder=R, **more):
    return pd.read_csv(folder / f"{name}.csv", keep_default_na=False, na_values=[""], **more)


def usd(x, digits=2):
    """Dollars, with the minus sign in front and no negative zero."""
    x = round(float(x), digits)
    return ("-" if x < 0 else "") + f"${abs(x):,.{digits}f}"


def pct(x, digits=0):
    return f"{x:.{digits}f}%"


def table(d, right=()):
    """A Markdown table: text on the left, numbers on the right, with true minus signs."""
    d = d.astype(str)
    text = [c not in right and d[c].str.contains("[A-Za-z]").any() and not d[c].str.contains(r"\d").all() for c in d.columns]
    d = d.apply(lambda c: c.str.replace("$", r"\$", regex=False).str.replace("^-", "\u2212", regex=True))
    return Markdown(d.to_markdown(index=False, disable_numparse=True, colalign=["left" if t else "right" for t in text]))


# Freight today: the past 12 months of air and ocean imports that meet the plan's rules
monthly = read("monthly", P, parse_dates=["month"])
recent = monthly[monthly.month >= "2025-11-01"].groupby(["product", "method"])[["value", "weight_kg", "charges"]].sum()
recent["per_kg"], recent["share"] = recent.charges / recent.weight_kg, 100 * recent.charges / recent.value
recent["value_per_kg"] = recent.value / recent.weight_kg

# What freight cost goes with
head = read("regression_headline").set_index(["run", "measure"])
OCEAN10, TWICE, AIR5 = "Ocean: Change in Freight per Kg for 10% More Value per Kg", "Change in Freight per Kg for Twice the Weight", "Air Compared With Ocean at $5 per Kg, Times"
main = head.loc["Main"]
year = read("regression_time_effects").query("run == 'Main' and kind == 'year'").astype({"period": int}).set_index("period")
by_method = monthly.groupby("method")[["value", "weight_kg", "charges"]].sum()

# Duty
duty = read("duty_rate_by_product", parse_dates=["month"])
all_duty = duty.groupby("month")[["cleared_value", "estimated_duty"]].sum()
all_duty = 100 * all_duty.estimated_duty / all_duty.cleared_value
coffee_duty = duty[duty["product"] == "Coffee"].set_index("month").duty_rate_pct

# Why landed cost changed
bridge = read("landed_cost_bridge")
now = bridge[bridge.start.notna() & bridge.periods.str.contains("2024") & bridge.periods.str.contains("2026")].set_index("product")
spike = bridge[bridge.periods == "2019 to 2022"].set_index("product")
more_duty_2024, more_duty_2026 = (now.duty_start > now.freight_start).sum(), (now.duty_end > now.freight_end).sum()

# Forecast test, budget, and exposure
test = read("forecast_test").set_index(["method", "model"])
budget = read("freight_budget").set_index(["product", "method"])
usable = budget[budget.enough_data]
low, high = ({m: 100 * (usable[c] / usable.forecast - 1).xs(m, level="method").mean() for m in ("Ocean", "Air")} for c in ("low_80", "high_80"))
expo = read("exposure").set_index("product")
duty_bigger = (expo.duty_at_recent_high_adds_pct > expo.freight_at_top_of_range_adds_pct).sum()

# Air or ocean
air = read("air_break_even").set_index("product").sort_values("break_even_value_per_kg")
inputs = read("air_break_even_inputs")
both = recent.value.groupby("product").sum()
above = (air.pct_of_value_above * both).sum() / both.sum()
above_air = (air.pct_of_air_value_above * air.air_value).sum() / air.air_value.sum()

# Supplier countries
countries = read("country_comparison", dtype={"code": str})
options = countries[(countries.notice.isna()) & (countries.country != countries.largest_supplier) & (countries.weight_share >= 0.05)]
passed = options[options.worth_a_look]
price_larger = ((options.landed_cost_gap - options.freight_and_duty_gap_at_same_price).abs() > options.freight_and_duty_gap_at_same_price.abs()).sum()
top = passed[(passed.value >= 20e6) & (passed.freight_and_duty_gap_pct <= -3)].sort_values("value", ascending=False)

# The rows used
steps = read("removal_log", P / "checks")
lines_used = int(steps.loc[steps.reason.str.startswith("Used for") | (steps.removed == "Kept"), "rows_removed"].iloc[0])
no_weight_share = float(steps.loc[steps.reason.str.startswith("Truck") | steps.removed.str.startswith("No weight"), "pct_of_value"].iloc[0])
