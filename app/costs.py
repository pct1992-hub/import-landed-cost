"""The calculations behind the Landed Cost Planner. No Streamlit here, so every step can be tested.

Author: Peter Thompson
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

DATA = Path(__file__).resolve().parents[1] / "data" / "processed" / "app"
METHODS = ["Ocean", "Air"]
CANADA = {
    "Wine": (True, "Canadian wine in bottles, cans, boxes, kegs, or similar containers has been barred from import since September 29, 2026, so no price is shown."),
    "Spirits": (True, "Canadian spirits in bottles, cans, boxes, kegs, or similar containers have been barred from import since September 29, 2026, so no price is shown."),
    "Soft Drinks and Other": (False, "Non-alcoholic beer from Canada has been barred from import since September 29, 2026. This estimate is for the other drinks in the group."),
    "Cheese": (False, "Most Canadian cheese has had an added 50% duty since September 15, 2026."),
    "Beauty and Skin Care": (False, "Canadian lip, eye, and nail makeup has had an added 50% duty since August 22, 2026. The rate here is an average over all beauty products, so it is too low for those."),
    "Soap and Body Wash": (False, "Canadian bar soap has had an added 50% duty since October 30, 2026. The data ends too early to show it, so the rate here is too low for bar soap."),
    "Chocolate": (False, "Canadian sweetened cocoa powder has had an added 50% duty since October 30, 2026. The data ends too early to show it, so the rate here is too low for cocoa powder."),
}


def load():
    read = lambda name: pd.read_csv(DATA / f"{name}.csv")
    routes = read("routes")
    return {"routes": routes.set_index(["product", "country", "method"]), "duty": read("duty").set_index(["product", "country"]),
            "ranges": read("ranges").set_index(["method", "route_size", "months_ahead"]), "bridges": read("bridges"),
            "about": json.loads((DATA / "about.json").read_text(encoding="utf-8")), "months": [c for c in routes.columns if c[:2] == "20"]}


def notice(product, country):
    """A dated notice for Canada, and whether it blocks the price."""
    return CANADA.get(product, (False, None)) if country == "Canada" else (False, None)


def freight(data, product, country, method, month, value_per_kg):
    """Estimated freight per kilogram with its 80% range, or None when there is too little data."""
    key = (product, country, method)
    if key not in data["routes"].index:
        return None
    r = data["routes"].loc[key]
    ahead = data["months"].index(month) + 1
    band = "1 to 3" if ahead <= 3 else "4 to 6" if ahead <= 6 else "7 to 12"
    relative = value_per_kg / r.value_per_kg
    rate = r[month] * relative ** data["about"]["slope"][method]
    around = data["ranges"].loc[(method, r.route_size, band)]
    low, high = data["about"]["usual_relative_value"]
    return {"rate": rate, "low": rate * around.low, "high": rate * around.high, "usual_value_per_kg": r.value_per_kg, "unusual": not low <= relative <= high}


def duty_rate(data, product, country):
    """Latest estimated duty rate in percent and the months it covers, or None."""
    key = (product, country)
    if key not in data["duty"].index:
        return None
    r = data["duty"].loc[key]
    return float(r.duty_rate_pct), r.period


def landed(value, weight, freight_total, duty_pct, added=0.0):
    """Landed cost and its parts, in dollars."""
    parts = {"Goods": value, "Freight": freight_total, "Estimated Duty": value * duty_pct / 100, "Your Added Costs": added}
    total = sum(parts.values())
    return {"parts": parts, "total": total, "per_kg": total / weight}


def holding(value, yearly_pct, days):
    """Cost of holding inventory while the goods travel."""
    return value * yearly_pct / 100 * days / 365


def air_break_even(data, product, country, month, yearly_pct, days_saved):
    """Value per kilogram above which holding cost saved covers the extra air freight. None when it cannot be found."""
    v = np.geomspace(0.1, 5000, 3000)
    o, a = (freight(data, product, country, m, month, v[0]) for m in METHODS)
    if o is None or a is None or days_saved <= 0 or yearly_pct <= 0:
        return None
    s = data["about"]["slope"]
    extra = a["rate"] * (v / v[0]) ** s["Air"] - o["rate"] * (v / v[0]) ** s["Ocean"]
    short = extra > holding(v, yearly_pct, days_saved)
    if short[-1]:
        return None
    return float(v[0] if not short.any() else v[len(v) - np.argmax(short[::-1])])


def money(x, cents=False):
    return f"{'-' if x < 0 else ''}${abs(x):,.{2 if cents else 0}f}"
