"""
Draw the charts for the report from the saved results.

Author: Peter Thompson

Saves  report/charts/*.png
Usage: python src/17_report_charts.py   (needs requirements-report.txt)
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
R, OUT = ROOT / "data" / "processed" / "results", ROOT / "report" / "charts"
INK, MUTED, GRID, GRAY = "#191919", "#5f6368", "#e4e6ea", "#6b7280"
OCEAN, AIR, FREIGHT, DUTY, UP, DOWN = "#257de0", "#f47230", "#0c8f83", "#8a4fd0", "#dc3c3d", "#257de0"
plt.rcParams.update({"font.family": ["Segoe UI", "Arial", "DejaVu Sans"], "font.size": 11, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": INK, "axes.axisbelow": True})
dollars = lambda x: f"\u2212${-x:,.2f}" if round(x, 2) < 0 else f"${abs(x):,.2f}"
money = FuncFormatter(lambda x, _: f"${x:,.2f}")


def panel(ax, grid):
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(length=0)
    ax.grid(axis=grid, color=GRID, linewidth=0.8)


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", pad_inches=0.08, metadata={"Software": None, "Author": "Peter Thompson"})
    plt.close(fig)


def duty_rate():
    """The estimated duty rate for all twelve products together, with the dates that changed it."""
    d = pd.read_csv(R / "duty_rate_by_product.csv", parse_dates=["month"]).query("month >= '2024-01-01'").groupby("month")[["cleared_value", "estimated_duty"]].sum()
    rate = 100 * d.estimated_duty / d.cleared_value
    rate.index = rate.index + pd.Timedelta(days=14)   # each point sits in the middle of its month
    fig, ax = plt.subplots(figsize=(9, 3.9))
    panel(ax, "y")
    ax.plot(rate.index, rate, color=DUTY, linewidth=2.2)
    events = [("2025-04-05", "Reciprocal\nduties began", "right"), ("2025-11-13", "Some farm\nproducts\nexempted", "left"),
              ("2026-02-24", "Emergency\nduties replaced\nby a surcharge", "left"), ("2026-07-24", "Section 301\nduties began", "left")]
    for when, what, side in events:
        x = pd.Timestamp(when)
        ax.axvline(x, color=GRAY, linewidth=0.9, linestyle=(0, (3, 3)))
        ax.text(x + pd.Timedelta(days=6 if side == "left" else -6), 17.6, what, fontsize=9, color=MUTED, va="top", ha=side)
    for month, dx, side in ((rate.idxmax(), -10, "right"), (rate.index[-1], 8, "left")):
        ax.plot(month, rate[month], "o", color=DUTY, markersize=6)
        ax.text(month + pd.Timedelta(days=dx), rate[month], f"{rate[month]:.1f}%", fontweight="bold", ha=side, va="center")
    ax.set(ylim=(0, 18), xlim=(pd.Timestamp("2023-12-20"), pd.Timestamp("2026-12-20")), ylabel="Share of Cleared Value")
    ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    ax.tick_params(axis="x", pad=8)
    ax.set_xticks(pd.date_range("2024-01-01", "2026-10-01", freq="6MS"))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: matplotlib.dates.num2date(x).strftime("%b %Y")))
    save(fig, "duty_rate.png")


def two_bars(d, columns, colors, names, label, xlabel, name, size=(8.6, 5.6)):
    fig, ax = plt.subplots(figsize=size)
    panel(ax, "x")
    y = np.arange(len(d))
    for k, (c, color, title) in enumerate(zip(columns, colors, names)):
        ax.barh(y + (k - 0.5) * 0.36, d[c], height=0.32, color=color, label=title)
        for yy, v in zip(y, d[c]):
            ax.text(max(v, 0) + d[columns].to_numpy().max() * 0.008, yy + (k - 0.5) * 0.36, label(v), va="center", fontsize=9)
    ax.axvline(0, color=GRAY, linewidth=0.9)
    ax.set_yticks(y, d.index)
    ax.invert_yaxis()
    ax.set_xlabel(xlabel)
    ax.legend(loc="lower right", frameon=False)
    return fig, ax, name


def freight_and_duty_change():
    b = pd.read_csv(ROOT / "data" / "processed" / "app" / "bridges.csv").query("from_year == 2024 and to_year == 2026").set_index("product").sort_values("duty", ascending=False)
    fig, ax, name = two_bars(b, ["freight", "duty"], [FREIGHT, DUTY], ["Freight", "Estimated Duty"], dollars, "Change in Dollars per Kilogram", "freight_and_duty_change.png")
    ax.xaxis.set_major_formatter(money)
    save(fig, name)


def exposure():
    e = pd.read_csv(R / "exposure.csv").set_index("product").sort_values("duty_at_recent_high_adds_pct", ascending=False)
    fig, ax, name = two_bars(e, ["freight_at_top_of_range_adds_pct", "duty_at_recent_high_adds_pct"], [FREIGHT, DUTY],
                             ["Freight at the Top of Its Range", "Estimated Duty Back at Its High since January 2025"], lambda v: f"{v:.1f}%", "Added to Landed Cost", "exposure.png")
    ax.set_xticks(range(0, 21, 5), [f"{x}%" for x in range(0, 21, 5)])
    save(fig, name)


def bridge(product="Chocolate"):
    b = pd.read_csv(ROOT / "data" / "processed" / "app" / "bridges.csv").query("product == @product and from_year == 2024 and to_year == 2026").iloc[0]
    parts = [("Product Price", b.price), ("Freight", b.freight), ("Estimated Duty", b.duty), ("Country Mix", b.country_mix)]
    fig, ax = plt.subplots(figsize=(8.6, 3.6))
    panel(ax, "y")
    ax.grid(False)   # every bar is labeled
    ax.bar(0, b.start, color=GRAY, width=0.62)
    ax.text(0, b.start + 0.12, dollars(b.start), ha="center", fontweight="bold")
    level = b.start
    for k, (title, v) in enumerate(parts, 1):
        ax.bar(k, max(abs(v), 0.03), bottom=min(level, level + v), color=GRAY if abs(v) < 0.005 else UP if v > 0 else DOWN, width=0.62)
        ax.plot([k - 0.69, k - 0.31], [level, level], color=GRAY, linewidth=0.8)
        ax.text(k, max(level, level + v) + 0.12, ("+" if round(v, 2) > 0 else "") + dollars(v), ha="center")
        level += v
    assert abs(level - b.end) < 1e-3
    ax.bar(5, b.end, color=GRAY, width=0.62)
    ax.text(5, b.end + 0.12, dollars(b.end), ha="center", fontweight="bold")
    ax.set_xticks(range(6), ["January to\nOctober 2024"] + [p[0] for p in parts] + ["January to\nOctober 2026"], color=INK)
    ax.set(ylim=(0, 11), ylabel="Dollars per Kilogram")
    ax.yaxis.set_major_formatter(lambda x, _: f"${x:.0f}")
    save(fig, "bridge.png")


def years():
    t = pd.read_csv(R / "regression_time_effects.csv").query("run == 'Main' and kind == 'year'").assign(period=lambda d: d.period.astype(int)).set_index("period")
    t.loc[2019] = {"run": "Main", "kind": "year", "pct_difference": 0, "low_95": 0, "high_95": 0}
    t = t.sort_index()
    fig, ax = plt.subplots(figsize=(8.6, 3.5))
    panel(ax, "y")
    ax.axhline(0, color=GRAY, linewidth=0.9)
    v = t.pct_difference.astype(float)
    ax.errorbar(t.index, v, yerr=[v - t.low_95.astype(float), t.high_95.astype(float) - v], fmt="o", color=FREIGHT, markersize=8, elinewidth=2, capsize=0)
    for x, y in v.items():
        if x == 2019:
            ax.text(x, -5.5, "Base Year", va="center", ha="center", fontsize=10)
        else:   # keep the small ones clear of the zero line
            ax.text(x + 0.13, y + (3.4 if abs(y) < 3 else 0), f"{y:+.0f}%".replace("-", "\u2212"), va="center", fontsize=10, ha="left")
    ax.set(ylabel="Difference from 2019", ylim=(-12, 78), xlim=(2016.6, 2026.8))
    ax.set_xticks(range(2017, 2027))
    ax.yaxis.set_major_formatter(lambda x, _: f"{x:.0f}%")
    save(fig, "years.png")


def budget():
    b = pd.read_csv(R / "freight_budget.csv")
    order = b[b.method == "Ocean"].sort_values("forecast", ascending=False)["product"]
    fig, axes = plt.subplots(1, 2, figsize=(9, 4.6), sharey=True, gridspec_kw={"wspace": 0.06})
    for ax, method, color in zip(axes, ("Ocean", "Air"), (OCEAN, AIR)):
        panel(ax, "x")
        d = b[b.method == method].set_index("product").loc[order]
        for y, (_, r) in enumerate(d.iterrows()):
            if r.enough_data:
                ax.plot([r.low_80, r.high_80], [y, y], color=color, linewidth=7, alpha=0.35, solid_capstyle="butt")
                ax.plot(r.forecast, y, "o", color=color, markersize=7)
            else:
                ax.text(0.06, y, "Not Enough Data", fontsize=9, color=MUTED, va="center")
        ax.set_title(method, fontsize=11.5, fontweight="bold", loc="left")
        ax.set_xlabel("Dollars per Kilogram")
        ax.set_xlim(0)
        ax.xaxis.set_major_formatter(money)
    axes[0].set_yticks(range(len(order)), order)
    axes[0].invert_yaxis()
    save(fig, "budget.png")


def air():
    a = pd.read_csv(R / "air_break_even.csv").set_index("product").sort_values("break_even_value_per_kg")
    fig, ax = plt.subplots(figsize=(8.6, 4.0))
    panel(ax, "x")
    y = np.arange(len(a))
    ax.hlines(y, a.low_95, a.high_95, color=INK, linewidth=5, alpha=0.18)
    ax.plot(a.break_even_value_per_kg, y, "D", color=INK, markersize=7, label="Mark Where Air Makes Sense, with 95% Range")
    ax.plot(a.air_value_per_kg, y, "o", color=AIR, markersize=8, label="Average Value of Goods Sent by Air")
    ax.plot(a.ocean_value_per_kg, y, "o", color=OCEAN, markersize=8, label="Average Value of Goods Sent by Ocean")
    ax.set_xscale("log")
    ax.set_xticks([1, 3, 10, 30, 100, 300], ["$1", "$3", "$10", "$30", "$100", "$300"])
    ax.minorticks_off()
    ax.set_yticks(y, a.index)
    ax.invert_yaxis()
    ax.set_xlabel("Value per Kilogram (Log Scale)")
    ax.legend(loc="upper center", bbox_to_anchor=(0.38, -0.15), ncol=2, frameon=False, fontsize=10)
    save(fig, "air_or_ocean.png")


if __name__ == "__main__":
    for draw in (duty_rate, freight_and_duty_change, bridge, years, budget, exposure, air):
        draw()
    print(*sorted(p.name for p in OUT.glob("*.png")))
