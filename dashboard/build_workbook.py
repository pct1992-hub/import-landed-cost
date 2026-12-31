"""Build import_cost_watch.twbx, the Import Cost Watch workbook for Tableau, from the files in data/processed.

Author: Peter Thompson

Usage: py dashboard/build_workbook.py [first page, 0 to 4] [output file]
"""

import hashlib
import json
import sys
import uuid
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data" / "processed"
EXTRACTS = ROOT / "dashboard" / "extracts"
FIRST = int(sys.argv[1]) if len(sys.argv) > 1 else 0
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "dashboard" / "import_cost_watch.twbx"
W, H = 1200, 900
BLUE, ORANGE, RED, INK, MUTED, TOTAL, LIGHT = "#257de0", "#f47230", "#dc3c3d", "#191919", "#595959", "#6b7280", "#c9ced6"
STEPS = ["#cfe4fb", "#9dc8f7", "#5b9fe8", "#1f66bd", "#0e3d7e"]  # light to dark, for amounts on the map
APP, CODE = "https://landed-cost-planner.streamlit.app", "https://github.com/pct1992-hub/import-landed-cost"
PARTS = ["Starting Landed Cost", "Product Price", "Freight", "Estimated Duty", "Country Mix", "Ending Landed Cost"]
MONEY, CENTS, DOLLARS, PCT, PCT1, WHOLE = 'c"$"#,##0.00;-"$"#,##0.00', 'c"$"#,##0.000;-"$"#,##0.000', 'c"$"#,##0;-"$"#,##0', "p0%", "p0.0%", "*0"
MILLIONS = 'c"$"#,##0.0"M"'
A = lambda v: quoteattr(str(v))
uid = lambda name: "{" + str(uuid.uuid5(uuid.NAMESPACE_URL, "import-landed-cost/" + name)).upper() + "}"
NL = "\u00c6&#10;"


# ---------- the small tables each page reads ----------
def read(name):
    return pd.read_csv(DATA / f"{name}.csv", keep_default_na=False)  # "NA" is Namibia, not a blank.


def tables():
    monthly, duty = read("monthly"), read("duty")
    monthly["Year"], duty["Year"] = monthly.month.str[:4].astype(int), duty.month.str[:4].astype(int)
    names = {"product": "Product", "country": "Country", "country_code": "Country Code", "method": "Method", "month": "Month", "value": "Import Value", "weight_kg": "Kilograms", "charges": "Charges"}
    monthly = monthly.rename(columns=names)
    amounts = ["Import Value", "Kilograms", "Charges"]
    t = {"freight": monthly.groupby(["Product", "Method", "Month", "Year"])[amounts].sum().reset_index()}

    b = pd.read_csv(DATA / "results" / "freight_budget.csv").dropna(subset="forecast")
    t["budget"] = pd.DataFrame({"Product": b["product"], "Method": b.method, "Forecast": b.forecast, "Low": b.low_80, "High": b.high_80, "Width": b.high_80 - b.low_80,
                                "Forecast and Range": [f"${f:.2f} (${lo:.2f} to ${hi:.2f})" for f, lo, hi in zip(b.forecast, b.low_80, b.high_80)]}).round(4)

    s = monthly.groupby(["Product", "Country", "Country Code", "Year", "Method"])[amounts].sum().reset_index()
    d = duty.rename(columns=names).groupby(["Product", "Country", "Country Code", "Year"])[["cleared_value", "estimated_duty"]].sum().reset_index().assign(Method="All Ways of Shipping")
    s = pd.concat([s, d.rename(columns={"cleared_value": "Cleared Value", "estimated_duty": "Estimated Duty"})]).fillna(0)
    t["sources"] = s.astype({c: "int64" for c in amounts + ["Cleared Value", "Estimated Duty"]})

    b = read("bridge")
    t["bridge"] = pd.DataFrame({"Product": b["product"], "From Year": b.from_year, "To Year": b.to_year, "Months Covered": b.months_covered, "Part Order": b.part_order, "Part": b.part, "Amount": b.amount_per_kg, "Bar Start": b.bar_start})

    line, last12 = read("break_even_line"), monthly[monthly.Month >= "2025-11-01"].groupby(["Product", "Country", "Method"])[amounts].sum().reset_index()
    dots = pd.DataFrame({"Product": last12.Product, "Series": last12.Method + " Countries", "Country": last12.Country, "Kind": "Dot", "Value per Kilogram": last12["Import Value"] / last12.Kilograms, "Freight": last12.Charges / last12.Kilograms})
    lines = [dots] + [pd.DataFrame({"Product": line["product"], "Series": name, "Country": "All Countries", "Kind": "Line", "Value per Kilogram": line.value_per_kg, "Freight": line[c]})
                      for name, c in (("Typical Ocean", "ocean_freight_per_kg"), ("Typical Air", "air_freight_per_kg"), ("Break-Even Line", "ocean_freight_per_kg"))]
    t["air_ocean"] = pd.concat(lines).round(5)

    # Freight follows a straight line on log scales, so the two ends of each line give every value in between.
    grid = np.geomspace(0.5, 20000, 4000)  # the same steps as src/12_air_or_ocean.py, so the marks match the findings
    v, flown, rows = grid[grid <= 5000], pd.read_csv(DATA / "results" / "air_break_even.csv").set_index("product"), []
    for p, g in line.groupby("product"):
        at = lambda c: np.exp(np.polyval(np.polyfit(np.log(g.value_per_kg), np.log(g[c]), 1), np.log(v)))
        rows.append(pd.DataFrame({"Product": p, "Value per Kilogram": v, "Extra Air Freight": at("air_freight_per_kg") - at("ocean_freight_per_kg"), "Average Value by Air": flown.air_value_per_kg[p]}))
    t["marks"] = pd.concat(rows).round(5)

    b = read("backtest")
    b["miss"] = b.error.abs() * b.weight_kg
    b = b.groupby(["method", "months_ahead"])[["miss", "weight_kg"]].sum()
    t["error"] = (b.miss / b.weight_kg).round(6).rename("Average Error").reset_index().rename(columns={"method": "Method", "months_ahead": "Months Ahead"})
    t["link"] = pd.DataFrame({"Link": ["Price Your Own Shipment: Open the Landed Cost Planner"], "Order": [1]})
    return t


T = tables()
PRODUCTS = sorted(T["freight"].Product.unique())


# ---------- parameters: the menus a reader can change ----------
def listed(caption, n, kind, value, members, fmt=None):
    q = (lambda v: f'"{v}"') if kind == "string" else str
    return (f"<column caption={A(caption)} datatype='{kind}'{' default-format=' + A(fmt) if fmt else ''} name='[Parameter {n}]' param-domain-type='list' role='measure' type='{'nominal' if kind == 'string' else 'quantitative'}' value={A(q(value))}>"
            f"<calculation class='tableau' formula={A(q(value))} /><members>" + "".join(f"<member value={A(q(m))} />" for m in members) + "</members></column>")


P = lambda n: f"[Parameters].[Parameter {n}]"
PARAMS = (listed("Product", 1, "string", "Chocolate", PRODUCTS) + listed("Shipping Method for the Two Tables", 2, "string", "Ocean", ["Ocean", "Air"])
          + listed("Shipping Method", 3, "string", "Air and Ocean", ["Air and Ocean", "Ocean", "Air"]) + listed("Color the Map By", 4, "string", "Estimated Duty Rate", ["Estimated Duty Rate", "Freight per Kilogram"])
          + listed("From Year", 5, "integer", 2024, range(2017, 2026), WHOLE) + listed("To Year", 6, "integer", 2026, range(2018, 2027), WHOLE)
          + listed("Extra Days at Sea", 7, "integer", 25, range(5, 65, 5), WHOLE) + listed("Yearly Cost of Holding Inventory", 8, "real", 0.2, [0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4], PCT))

# ---------- data sources: number formats, then calculated fields as (name, caption, formula, kind, format) ----------
FORMATS = {"Import Value": DOLLARS, "Amount": MONEY, "Bar Start": MONEY, "Forecast": MONEY, "Low": MONEY, "High": MONEY, "Year": WHOLE, "From Year": WHOLE, "To Year": WHOLE, "Value per Kilogram": MONEY, "Freight": MONEY,
           "Average Value by Air": DOLLARS, "Average Error": CENTS, "Kilograms": "*#,##0"}
DIMENSIONS = {"Year", "From Year", "To Year", "Part Order", "Months Ahead", "Order"}
bands = lambda x, cuts, names: "IF ISNULL({0}) THEN 'Not Enough Data' ".format(x) + "".join(f"ELSEIF {x} < {c} THEN '{n}' " for c, n in zip(cuts, names)) + f"ELSE '{names[-1]}' END"
FREIGHT_BANDS = ["$0.00 to $0.10", "$0.10 to $0.20", "$0.20 to $0.40", "$0.40 to $1.00", "$1.00 or More"]
DUTY_BANDS = ["  0% to 2%", "  2% to 5%", "  5% to 10%", " 10% to 20%", " 20% or More"]  # the spaces keep the legend in order
on_map = f"({P(3)} = 'Air and Ocean' OR [Method] = {P(3)})"
saved = f"[Value per Kilogram] * {P(8)} * {P(7)} / 365"
CALCS = {
    "freight": [("Rate", "Freight per Kilogram", "SUM([Charges]) / SUM([Kilograms])", "real", MONEY), ("Product", "Chosen Product", f"[Product] = {P(1)}", "boolean", None), ("Method", "Chosen Method", f"[Method] = {P(2)}", "boolean", None),
                ("Base", "Freight per Kilogram in 2019", "{FIXED [Product], [Method] : SUM(IF [Year] = 2019 THEN [Charges] END) / SUM(IF [Year] = 2019 THEN [Kilograms] END)}", "real", MONEY),
                ("Change", "Change from 2019", "SUM([Charges]) / SUM([Kilograms]) / MIN([c_Base]) - 1", "real", PCT)],
    "budget": [("Method", "Chosen Method", f"[Method] = {P(2)}", "boolean", None)],
    "sources": [("Value", "Value", f"SUM(IF {on_map} THEN [Import Value] END) / 1000000", "real", MILLIONS),
                ("Freight", "Freight per Kg", f"SUM(IF {on_map} THEN [Charges] END) / SUM(IF {on_map} THEN [Kilograms] END)", "real", MONEY),
                ("Duty", "Duty Rate", "SUM([Estimated Duty]) / SUM([Cleared Value])", "real", PCT1),
                ("Band", "Duty Rate or Freight per Kilogram", f"IF {P(4)} = 'Freight per Kilogram' THEN ({bands('[c_Freight]', (0.1, 0.2, 0.4, 1), FREIGHT_BANDS)}) ELSE ({bands('[c_Duty]', (0.02, 0.05, 0.1, 0.2), DUTY_BANDS)}) END", "string", None)],
    "bridge": [("Chosen", "Chosen Bridge", f"[Product] = {P(1)} AND [From Year] = {P(5)} AND [To Year] = {P(6)}", "boolean", None), ("Years", "Chosen Years", f"[From Year] = {P(5)} AND [To Year] = {P(6)}", "boolean", None),
               ("Effect", "Effect", "IF MIN([Part Order]) = 1 OR MIN([Part Order]) = 6 THEN 'Landed Cost' ELSEIF SUM([Amount]) >= 0 THEN 'Raised Cost' ELSE 'Lowered Cost' END", "string", None),
               ("Start", "Starting Landed Cost per Kilogram", "{FIXED [Product], [From Year], [To Year] : SUM(IF [Part Order] = 1 THEN [Amount] END)}", "real", MONEY),
               ("Share", "Change as a Share of Starting Landed Cost", "IF MIN([Part Order]) = 1 OR MIN([Part Order]) = 6 THEN 0 ELSE SUM([Amount]) / MIN([c_Start]) END", "real", PCT)],
    "air_ocean": [("Product", "Chosen Product", f"[Product] = {P(1)}", "boolean", None), ("Dot", "Freight per Kilogram", "SUM(IF [Kind] = 'Dot' THEN [Freight] END)", "real", MONEY),
                  ("Line", "Freight per Kilogram on the Line", f"SUM(IF [Series] = 'Break-Even Line' THEN [Freight] + {saved} ELSEIF [Kind] = 'Line' THEN [Freight] END)", "real", MONEY)],
    "marks": [("Mark", "Value per Kilogram Where Air Makes Sense", f"MIN(IF [Extra Air Freight] <= {saved} THEN [Value per Kilogram] END)", "real", DOLLARS),
              ("Flown", "Average by Air", "MIN([Average Value by Air])", "real", DOLLARS),
              ("Product", "Chosen Product", f"[Product] = {P(1)}", "boolean", None)],
    "error": [], "link": [],
}
METHODS, SERIES = {"Air": ORANGE, "Ocean": BLUE}, {"Air Countries": "#f9b48f", "Ocean Countries": "#9dc8f7", "Typical Air": ORANGE, "Typical Ocean": BLUE, "Break-Even Line": INK}
COLORS = {"freight": {"none:Method:nk": METHODS}, "budget": {"none:Method:nk": METHODS}, "error": {"none:Method:nk": METHODS},
          "sources": {"usr:c_Band:nk": {**dict(zip(FREIGHT_BANDS, STEPS)), **dict(zip(DUTY_BANDS, STEPS)), "Not Enough Data": LIGHT}},
          "bridge": {"usr:c_Effect:nk": {"Landed Cost": TOTAL, "Raised Cost": RED, "Lowered Cost": BLUE}},
          "air_ocean": {"none:Series:nk": SERIES}, "marks": {"none:c_Product:nk": {"true": BLUE, "false": "#a9c9ee"}}}


def kind_of(s, c):
    x = T[s][c]
    return "date" if c == "Month" else "integer" if pd.api.types.is_integer_dtype(x) else "real" if pd.api.types.is_float_dtype(x) else "string"


def column(s, c):
    kind, f = kind_of(s, c), f" default-format={A(FORMATS[c])}" if c in FORMATS else ""
    place = " semantic-role='[Country].[ISO3166_2]'" if c == "Country Code" else ""
    if kind in ("string", "date") or c in DIMENSIONS:
        return f"<column datatype='{kind}'{f} name='[{c}]' role='dimension'{place} type='{'nominal' if kind == 'string' else 'ordinal'}' />"
    return f"<column aggregation='Sum' datatype='{kind}'{f} name='[{c}]' role='measure' type='quantitative' />"


def calc(name, caption, formula, kind, fmt):
    f = f" default-format={A(fmt)}" if fmt else ""
    role = {"boolean": "role='dimension' type='nominal'", "string": "role='measure' type='nominal'"}.get(kind, "role='measure' type='quantitative'")
    return f"<column caption={A(caption)} datatype='{kind}'{f} name='[c_{name}]' {role}><calculation class='tableau' formula={A(formula)} /></column>"


def columns(s):
    return "".join(column(s, c) for c in T[s].columns) + "".join(calc(*c) for c in CALCS[s])


def instance(code):
    d, name, k = code.split(":")
    return f"<column-instance column={A('[' + name + ']')} derivation='{dict(none='None', sum='Sum', avg='Avg', min='Min', usr='User', attr='Attribute')[d]}' name={A('[' + code + ']')} pivot='key' type='{dict(nk='nominal', ok='ordinal', qk='quantitative')[k]}' />"


def datasource(s):
    cols = "".join(f"<column datatype='{kind_of(s, c)}' name={A(c)} ordinal='{i}' />" for i, c in enumerate(T[s].columns))
    bucket = lambda b: b if b in ("true", "false") else escape(f'"{b}"')
    maps = "".join(f"<encoding attr='color' field='[{f}]' type='palette'>" + "".join(f"<map to='{c}'><bucket>{bucket(b)}</bucket></map>" for b, c in m.items()) + "</encoding>" for f, m in COLORS.get(s, {}).items())
    return (f"<datasource caption='{s}' inline='true' name='federated.{s}' version='18.1'><connection class='federated'><named-connections><named-connection caption='{s}' name='textscan.{s}'>"
            f"<connection class='textscan' directory='Data' filename='{s}.csv' password='' server='' /></named-connection></named-connections>"
            f"<relation connection='textscan.{s}' name='{s}.csv' table='[{s}#csv]' type='table'><columns character-set='UTF-8' header='yes' locale='en_US' separator=','>{cols}</columns></relation></connection>"
            f"<aliases enabled='yes' />{columns(s)}{''.join(map(instance, COLORS.get(s, {})))}"
            f"<extract count='-1' enabled='true' units='records'><connection access_mode='readonly' authentication='auth-none' author-locale='en_US' class='hyper' dbname='Data/Extracts/{s}.hyper' default-settings='hyper' "
            f"schema='Extract' sslmode='' tablename='Extract' update-time='12/31/2026 07:00:00 PM' username='tableau_internal_user'><relation name='Extract' table='[Extract].[Extract]' type='table' /></connection></extract>"
            f"<layout dim-ordering='alphabetic' dim-percentage='0.5' measure-percentage='0.4' measure-ordering='alphabetic' show-structure='true' /><style><style-rule element='mark'>{maps}</style-rule></style></datasource>")


# ---------- worksheets ----------
def run(text, size=10, color="#333333", bold=False):
    return f"<run{' bold=' + chr(39) + 'true' + chr(39) if bold else ''} fontcolor='{color}' fontsize='{size}'>{text}</run>"


ref = lambda s, code: f"[federated.{s}].[{code}]"
show = lambda field: f"<![CDATA[<{field}>]]>"
nest = lambda parts: parts[0] if len(parts) == 1 else f"({parts[0]} / {nest(parts[1:])})"
enc = lambda s, **k: "".join(f"<{n} column='{ref(s, c)}' />" for n, cs in k.items() for c in (cs if isinstance(cs, (list, tuple)) else [cs]))
width = lambda s, code, w: f"<format attr='width' field='{ref(s, code)}' value='{w}' />"
headers = lambda s, w: "<style-rule element='header'><format attr='color' value='#333333' />" + "".join(width(s, c, n) for c, n in w.items()) + "</style-rule>"
axis = lambda f, scope, text: f"<format attr='title' class='0' field='{f}' scope='{scope}' value={A(text)} />"
hide_axis = lambda f, scope: f"<format attr='display' class='0' field='{f}' scope='{scope}' value='false' />"
space = lambda f, scope, more: f"<encoding attr='space' class='0' field='{f}' field-type='quantitative' {more} scope='{scope}' type='space' />"
axes = lambda *parts: "<style-rule element='axis'>" + "".join(parts) + "</style-rule>"
manual = lambda f, vals: f"<manual-sort column='{f}' direction='ASC'><dictionary>" + "".join(f"<bucket>{escape(chr(34) + v + chr(34))}</bucket>" for v in vals) + "</dictionary></manual-sort>"
by = lambda f, using, way="DESC": f"<computed-sort column='{f}' direction='{way}' using='{using}' />"
diverge = lambda f, limit: (f"<style-rule element='mark'><encoding attr='color' center='0.0' field='{f}' max='{limit}' min='-{limit}' type='custom-interpolated'><color-palette custom='true' name='' type='ordered-diverging'>"
                            "<color>#8dbcf1</color><color>#f7f7f7</color><color>#f0a3a3</color></color-palette></encoding></style-rule>")


def tooltip(s, first, rows):
    body = run(show(ref(s, first)), 10, INK, True) if first else ""
    for name, code in rows:
        body += run((NL if body else "") + escape(name) + ": ", 9, MUTED) + run(show(ref(s, code)), 9, INK, True)
    return f"<customized-tooltip show-buttons='false'><formatted-text>{body}</formatted-text></customized-tooltip>"


def pane(mark, encodings="", tip="", labels=False, size=None, fill=None, more="", attrs="", label=""):
    return (f"<pane {attrs} selection-relaxation-option='selection-relaxation-allow'><view><breakdown value='auto' /></view><mark class='{mark}' /><encodings>{encodings}</encodings>{tip}{label}"
            f"<style><style-rule element='mark'><format attr='mark-labels-show' value='{'true' if labels or label else 'false'}' /><format attr='mark-labels-cull' value='false' />"
            f"{f'''<format attr='size' value='{size}' />''' if size else ''}{f'''<format attr='mark-color' value='{fill}' />''' if fill else ''}{more}</style-rule></style></pane>")


SHEETS = {}


def sheet(name, s, title, subtitle, codes, rows, cols, panes, style="", true=None, shared=(), extra="", sorts="", world=False, more=""):
    """true: a yes-or-no field to keep. shared: (field, group, starting member) menus that act on several sheets."""
    head = run(title, 12, INK, True) + (run(NL + subtitle, 9, MUTED) if subtitle else "")
    flt, keep = "", []
    if true:
        code = f"none:{true}:nk"
        keep.append(code)
        flt += f"<filter class='categorical' column='{ref(s, code)}'><groupfilter function='member' level='[{code}]' member='true' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' /></filter>"
    for code, group, member in shared:
        keep.append(code)
        inside = (f"<groupfilter function='member' level='[{code}]' member='{member}' user:ui-domain='database' user:ui-enumeration='inclusive' user:ui-marker='enumerate' />" if member
                  else f"<groupfilter function='level-members' level='[{code}]' user:ui-enumeration='all' user:ui-marker='enumerate' />")
        flt += f"<filter class='categorical' column='{ref(s, code)}' filter-group='{group}'>{inside}</filter>"
    slices = f"<slices>{''.join(f'<column>{ref(s, c)}</column>' for c in keep)}</slices>" if keep else ""
    SHEETS[name] = (f"<worksheet name={A(name)}><layout-options><title><formatted-text>{head}</formatted-text></title></layout-options><table><view><datasources><datasource caption='{s}' name='federated.{s}' /><datasource name='Parameters' /></datasources>"
                    f"{'''<mapsources><mapsource name='Tableau' /></mapsources>''' if world else ''}<datasource-dependencies datasource='Parameters'>{PARAMS}</datasource-dependencies>"
                    f"<datasource-dependencies datasource='federated.{s}'>{columns(s)}{''.join(map(instance, dict.fromkeys(list(codes) + keep)))}</datasource-dependencies>"
                    f"{flt}{extra}{sorts}{slices}<aggregation value='true' /></view><style>{style}{more}</style><panes>{panes}</panes><rows>{rows}</rows><cols>{cols}</cols></table><simple-id uuid='{uid('ws/' + name)}' /></worksheet>")


f, u, s, b, o, k, e = "freight", "budget", "sources", "bridge", "air_ocean", "marks", "error"
product, method = show(P(1)), show(P(2))
rate, month = ref(f, "usr:c_Rate:qk"), ref(f, "none:Month:qk")
sheet("Freight by Month", f, product + ": Freight per Kilogram by Month", "Air and ocean have their own scales, because air costs far more per kilogram.", ["none:Method:nk", "none:Month:qk", "usr:c_Rate:qk", "sum:Kilograms:qk"],
      f"({ref(f, 'none:Method:nk')} * {rate})", month,
      pane("Line", enc(f, color="none:Method:nk", tooltip="sum:Kilograms:qk"), tooltip(f, "none:Method:nk", [("Month", "none:Month:qk"), ("Freight per kilogram", "usr:c_Rate:qk"), ("Kilograms", "sum:Kilograms:qk")])),
      style=axes(space(rate, "rows", "range-type='independent'"), axis(rate, "rows", "$ per Kg"), axis(month, "cols", "")), true="c_Product")
sheet("Freight by Year", f, method + " Freight per Kilogram by Year", "Red is above 2019 and blue is below. 2026 covers January to October.", ["none:Product:nk", "none:Year:ok", "usr:c_Rate:qk", "usr:c_Change:qk"],
      ref(f, "none:Product:nk"), ref(f, "none:Year:ok"), pane("Square", enc(f, color="usr:c_Change:qk", text="usr:c_Rate:qk"), tooltip(f, "none:Product:nk", [("Year", "none:Year:ok"), ("Freight per kilogram", "usr:c_Rate:qk"), ("Change from 2019", "usr:c_Change:qk")]), labels=True),
      style=diverge(ref(f, "usr:c_Change:qk"), 1) + "<style-rule element='cell'><format attr='text-align' value='center' /><format attr='font-size' value='8' /></style-rule>" + headers(f, {"none:Product:nk": 140}), true="c_Method")
low, mid = ref(u, "sum:Low:qk"), ref(u, "sum:Forecast:qk")
sheet("Freight Budget", u, method + " Freight Budget for the Next 12 Months", "Forecast per kilogram for November 2026 to October 2027. The bar is the 80% range.", ["none:Product:nk", "none:Forecast and Range:nk", "none:Method:nk", "sum:Low:qk", "sum:Forecast:qk", "sum:High:qk", "sum:Width:qk"],
      nest([ref(u, "none:Product:nk"), ref(u, "none:Forecast and Range:nk")]), f"({low} + {mid})",
      pane("Automatic") + "".join(pane(m, encoding, tooltip(u, "none:Product:nk", [("Forecast", "sum:Forecast:qk"), ("Low end", "sum:Low:qk"), ("High end", "sum:High:qk")]), size=z, fill=c, attrs=f"id='{i}' x-axis-name='{x}'")
                                  for i, m, x, encoding, z, c in ((1, "GanttBar", low, enc(u, size="sum:Width:qk", tooltip=["sum:Forecast:qk", "sum:High:qk"]), None, "#9dc8f7"), (2, "Circle", mid, enc(u, tooltip=["sum:Low:qk", "sum:High:qk"]), "1.2", "#0e3d7e"))),
      style=axes(space(mid, "cols", "fold='true' synchronized='true'"), hide_axis(mid, "cols"), axis(low, "cols", "Freight per Kilogram")) + headers(u, {"none:Product:nk": 140, "none:Forecast and Range:nk": 145}), true="c_Method")

MENUS = [("none:Product:nk", 12, None), ("none:Year:ok", 13, 2026)]  # not group 2: Tableau drops the data source from that group when it saves
enough = f"<filter class='quantitative' column='{ref(s, 'usr:c_Value:qk')}' included-values='in-range'><min>0.1</min></filter>"
facts = [("Import value", "usr:c_Value:qk"), ("Freight per kilogram", "usr:c_Freight:qk"), ("Estimated duty rate", "usr:c_Duty:qk")]
sheet("Map of Sources", s, show(P(4)) + " by Country", "Larger circles are larger import values. Countries with at least $100,000 are shown.", ["none:Country Code:nk", "none:Country:nk", "usr:c_Value:qk", "usr:c_Freight:qk", "usr:c_Duty:qk", "usr:c_Band:nk"],
      f"[federated.{s}].[Latitude (generated)]", f"[federated.{s}].[Longitude (generated)]",
      pane("Circle", enc(s, color="usr:c_Band:nk", size="usr:c_Value:qk", lod=["none:Country Code:nk", "none:Country:nk"], tooltip=["usr:c_Freight:qk", "usr:c_Duty:qk"]), tooltip(s, "none:Country:nk", facts), size="2.6",
           more="<format attr='has-stroke' value='true' /><format attr='stroke-color' value='#ffffff' /><format attr='mark-transparency' value='225' />"), shared=MENUS, extra=enough, world=True)
value = ref(s, "usr:c_Value:qk")
sheet("Largest Sources", s, "Largest Sources", "Sorted by import value. Duty rates are estimated. Scroll for more.", ["none:Country:nk", "usr:c_Value:ok", "usr:c_Freight:ok", "usr:c_Duty:ok", "usr:c_Value:qk", "usr:c_Freight:qk", "usr:c_Duty:qk"],
      nest([ref(s, x) for x in ("none:Country:nk", "usr:c_Value:ok", "usr:c_Freight:ok", "usr:c_Duty:ok")]), value, pane("Bar", enc(s, tooltip=["usr:c_Freight:qk", "usr:c_Duty:qk"]), tooltip(s, "none:Country:nk", facts), fill=BLUE),
      style=axes(hide_axis(value, "cols")) + headers(s, {"none:Country:nk": 110, "usr:c_Value:ok": 72, "usr:c_Freight:ok": 96, "usr:c_Duty:ok": 68}), shared=MENUS, extra=enough, sorts=by(ref(s, "none:Country:nk"), value))

start, years = ref(b, "sum:Bar Start:qk"), show(P(5)) + " to " + show(P(6))
sheet("Landed Cost Bridge", b, product + ": Landed Cost per Kilogram, " + years, "What raised or lowered the cost. If it's blank, choose a To Year after the From Year.", ["none:Part:nk", "sum:Bar Start:qk", "sum:Amount:qk", "usr:c_Effect:nk", "attr:Months Covered:nk"],
      ref(b, "none:Part:nk"), start, pane("GanttBar", enc(b, color="usr:c_Effect:nk", size="sum:Amount:qk", text="sum:Amount:qk", tooltip="attr:Months Covered:nk"), tooltip(b, "none:Part:nk", [("Amount per kilogram", "sum:Amount:qk"), ("Months covered", "attr:Months Covered:nk")]), labels=True),
      style=axes(axis(start, "cols", "Dollars per Kilogram")) + headers(b, {"none:Part:nk": 135}), true="c_Chosen", sorts=manual(ref(b, "none:Part:nk"), PARTS))
sheet("Every Product", b, "Every Product, " + years, "Dollars per kilogram. Red raised the cost and blue lowered it. Darker is a larger share of the starting cost.", ["none:Product:nk", "none:Part:nk", "sum:Amount:qk", "usr:c_Share:qk"],
      ref(b, "none:Product:nk"), ref(b, "none:Part:nk"), pane("Square", enc(b, color="usr:c_Share:qk", text="sum:Amount:qk"), tooltip(b, "none:Product:nk", [("Part", "none:Part:nk"), ("Amount per kilogram", "sum:Amount:qk"), ("Share of the starting cost", "usr:c_Share:qk")]), labels=True),
      style=diverge(ref(b, "usr:c_Share:qk"), 0.4) + "<style-rule element='cell'><format attr='text-align' value='center' /><format attr='font-size' value='9' /></style-rule>" + headers(b, {"none:Product:nk": 140}), true="c_Years", sorts=manual(ref(b, "none:Part:nk"), PARTS))

dot, path, worth = ref(o, "usr:c_Dot:qk"), ref(o, "usr:c_Line:qk"), ref(o, "none:Value per Kilogram:qk")
sheet("Air or Ocean", o, product + ": Freight and Value per Kilogram", "Air makes sense on cost where the typical air line is below the break-even line. Dots are countries.",
      ["none:Series:nk", "none:Country:nk", "none:Value per Kilogram:qk", "usr:c_Dot:qk", "usr:c_Line:qk"], f"({dot} + {path})", worth,
      pane("Automatic") + pane("Circle", enc(o, color="none:Series:nk", lod="none:Country:nk"), tooltip(o, "none:Country:nk", [("Series", "none:Series:nk"), ("Value per kilogram", "none:Value per Kilogram:qk"), ("Freight per kilogram", "usr:c_Dot:qk")]), size="1.1", attrs=f"id='1' y-axis-name='{dot}'")
      + pane("Line", enc(o, color="none:Series:nk"), tooltip(o, "none:Series:nk", [("Value per kilogram", "none:Value per Kilogram:qk"), ("Freight per kilogram", "usr:c_Line:qk")]), attrs=f"id='2' y-axis-name='{path}'"),
      style=axes(space(dot, "rows", "scale='log'"), space(path, "rows", "fold='true' scale='log' synchronized='true'"), hide_axis(path, "rows"), axis(dot, "rows", "Freight per Kilogram (Log Scale)"),
                 space(worth, "cols", "max='500' min='0.5' range-type='fixed' scale='log'"), axis(worth, "cols", "Value per Kilogram (Log Scale)")), true="c_Product", more="<style-rule element='worksheet'><format attr='show-null-value-warning' value='false' /></style-rule>")
mark = ref(k, "usr:c_Mark:qk")
sheet("Where Air Makes Sense", k, "Value per Kilogram Where Air Makes Sense", "Average by Air is what goods that flew were worth.", ["none:Product:nk", "usr:c_Flown:ok", "usr:c_Mark:qk", "none:c_Product:nk"],
      nest([ref(k, "none:Product:nk"), ref(k, "usr:c_Flown:ok")]), mark, pane("Bar", enc(k, color="none:c_Product:nk", text="usr:c_Mark:qk"), tooltip(k, "none:Product:nk", [("Air makes sense above", "usr:c_Mark:qk"), ("Average value of goods that flew", "usr:c_Flown:ok")]), labels=True),
      style=axes(hide_axis(mark, "cols")) + headers(k, {"none:Product:nk": 140, "usr:c_Flown:ok": 105}), sorts=by(ref(k, "none:Product:nk"), mark, "ASC"))
miss = ref(e, "sum:Average Error:qk")
sheet("Forecast Error", e, "Average Forecast Error per Kilogram, by Months Ahead", "The test year, November 2025 to October 2026. Air and ocean have their own scales.", ["none:Method:nk", "none:Months Ahead:ok", "sum:Average Error:qk"],
      f"({ref(e, 'none:Method:nk')} * {miss})", ref(e, "none:Months Ahead:ok"), pane("Bar", enc(e, color="none:Method:nk", text="sum:Average Error:qk"), tooltip(e, "none:Method:nk", [("Months ahead", "none:Months Ahead:ok"), ("Average error", "sum:Average Error:qk")]), labels=True),
      style=axes(space(miss, "rows", "range-type='independent'"), axis(miss, "rows", "Average Error")))
link = ref("link", "none:Link:nk")
sheet("App Link", "link", "Landed Cost Planner", "", ["none:Link:nk"], "", "", pane("Text", enc("link", text="none:Link:nk"), f"<customized-tooltip show-buttons='false'><formatted-text>{run('Opens ' + APP, 9, INK)}</formatted-text></customized-tooltip>",
      label=f"<customized-label><formatted-text>{run(show(link), 10, '#1f66bd', True)}</formatted-text></customized-label>"), style="<style-rule element='cell'><format attr='text-align' value='right' /><format attr='vertical-align' value='center' /></style-rule>")
for x in SHEETS.values():
    ET.fromstring(x.replace("user:", "user_"))

# ---------- the findings each page states, worked out from the data ----------
fr = T["freight"]
same = fr[(fr.Method == "Ocean") & (fr.Month.str[5:7].astype(int) <= 10)].groupby(["Product", "Year"])[["Charges", "Kilograms"]].sum()
same = (same.Charges / same.Kilograms).unstack()
full = fr[fr.Method == "Ocean"].groupby(["Product", "Year"])[["Charges", "Kilograms"]].sum()
peaked, above = ((full.Charges / full.Kilograms).unstack().idxmax(axis=1) == 2022).sum(), (same[2026] > same[2019]).sum()
now = T["sources"].query("Year == 2026").groupby("Country")[["Import Value", "Cleared Value", "Estimated Duty"]].sum()
share = now["Import Value"].nlargest(2) / now["Import Value"].sum()
then = read("duty").query("'2024-01-01' <= month <= '2024-10-01'").groupby("country")[["cleared_value", "estimated_duty"]].sum()
duty_now, duty_then = 100 * now["Estimated Duty"] / now["Cleared Value"], 100 * then.estimated_duty / then.cleared_value
be = pd.read_csv(DATA / "results" / "air_break_even.csv").merge(pd.read_csv(DATA / "results" / "exposure.csv")[["product", "value"]], on="product")
over = (be.pct_of_value_above * be.value).sum() / be.value.sum()
tested = pd.read_csv(DATA / "results" / "forecast_test.csv").query("used").set_index("method")
WORDS = dict(enumerate("zero one two three four five six seven eight nine ten eleven twelve".split()))
assert list(share.index) == ["Italy", "France"] and round(duty_now["Italy"]) == round(duty_now["France"]) and 0.24 < share.sum() < 0.265 and peaked == 10 and round(over, 1) == 0.9, (share, peaked, over)
FACTS = {"peaked": int(peaked), "above": int(above), "share": float(share.sum()), "over": float(over), "duty_now": duty_now[["Italy", "France", "Mexico"]].round(2).to_dict(), "duty_then": duty_then[["Italy", "France", "Mexico"]].round(2).to_dict()}

# ---------- dashboards ----------
PAGES = {"Freight Cost Over Time": 175, "Where It Comes From": 165, "What Changed": 125, "Air vs. Ocean": 120, "Method and Limitations": 185}
counter = iter(range(10, 900))


def zone(x, y, w, h, attrs, inner=""):
    at = lambda v, all_of_it: round(v / all_of_it * 1e5)  # round the edges, so neighbors never overlap
    return f"<zone h='{at(y + h, H) - at(y, H)}' id='{next(counter)}' w='{at(x + w, W) - at(x, W)}' x='{at(x, W)}' y='{at(y, H)}' {attrs}>{inner}<zone-style><format attr='margin' value='4' /></zone-style></zone>"


text = lambda x, y, w, h, body: zone(x, y, w, h, "forceUpdate='true' type-v2='text'", f"<formatted-text>{body}</formatted-text>")
param = lambda x, y, w, h, n: zone(x, y, w, h, f"mode='compact' param='{P(n)}' type-v2='paramctrl'")
ws = lambda x, y, w, h, name, more="": zone(x, y, w, h, f"name={A(name)}{more}")
menu = lambda x, y, w, h, name, code, mode: zone(x, y, w, h, f"mode='{mode}' name={A(name)} param='{ref(s, code)}' type-v2='filter' values='database'")
legend = lambda x, y, w, h, name, src, code, n=0: zone(x, y, w, h, f"name={A(name)} pane-specification-id='{n}' param='{ref(src, code)}' type-v2='color'")
bullets = lambda title, lines, size=10: run(title, 12, INK, True) + "".join(run(NL + escape(t), size) for t in lines)
note = lambda y, h, title, body: text(10, y, 1180, h, run(title, 11, INK, True) + run(NL + escape(body), 10))
top = lambda title, sub: text(10, 40, 1180, 36, run("Import Cost Watch: " + escape(title), 15, INK, True)) + text(10, 76, 1180, 30, run(escape(sub), 10, "#444444"))
SOURCE = text(10, 862, 1180, 36, run("Source: US Census Bureau, International Trade Data, January 2017 to October 2026. This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau. By Peter Thompson.", 8, MUTED))


def nav(current):
    out, x = "", 10
    for page, w in PAGES.items():
        fc, bg = ("#ffffff", BLUE) if page == current else (INK, "#e8eef5")
        out += zone(x, 4, w, 34, "type-v2='dashboard-object'", f"<button action='tabdoc:goto-sheet window-id=&quot;{uid('win/' + page)}&quot;' button-type='text'><button-visual-state><caption>{page}</caption>"
                    f"<button-caption-font-style bold='true' fontcolor='{fc}' fontname='Tableau Book' fontsize='9' /><format attr='background-color' value='{bg}' /></button-visual-state></button>")
        x += w + 5
    return out + ws(x, 4, 1190 - x, 34, "App Link", " show-title='false'")


BODY = {
    "Freight Cost Over Time": (["Freight by Month", "Freight by Year", "Freight Budget"], top("Ocean Freight Peaked in 2022 for Ten of Twelve Products", f"In January to October 2026, ocean freight per kilogram was still above the same months of 2019 for {WORDS[above]} of the twelve.")
        + param(10, 108, 260, 54, 1) + ws(10, 164, 1180, 274, "Freight by Month") + param(10, 438, 260, 54, 2) + legend(275, 438, 330, 54, "Freight by Year", f, "usr:c_Change:qk")
        + ws(10, 494, 630, 312, "Freight by Year") + ws(645, 494, 545, 312, "Freight Budget")
        + note(808, 54, "Read This with Care", "Freight is what importers reported to Customs, averaged over all shipments. Air can swing from month to month because few goods fly. Products without enough data have no budget range.")),
    "Where It Comes From": (["Map of Sources", "Largest Sources"], top("Italy and France Supplied a Quarter of the Value", f"In January to October 2026, estimated duty was about {duty_now['Italy']:.0f}% of value for both, up from {duty_then['Italy']:.1f}% for Italy and {duty_then['France']:.1f}% for France in the same months of 2024.")
        + menu(10, 108, 225, 54, "Map of Sources", "none:Product:nk", "checkdropdown") + menu(240, 108, 130, 54, "Map of Sources", "none:Year:ok", "dropdown") + param(375, 108, 170, 54, 3) + param(550, 108, 200, 54, 4)
        + ws(10, 164, 740, 560, "Map of Sources") + legend(10, 726, 740, 58, "Map of Sources", s, "usr:c_Band:nk") + ws(755, 108, 435, 676, "Largest Sources")
        + note(786, 76, "Read This with Care", "Country means where goods were made, not where they shipped from. Import value and freight cover air and ocean only, so most goods from Canada and Mexico are missing: they come by truck and rail. The duty rate covers every way of shipping. It is estimated duty, not duty paid, and it leaves out refunds. 2026 covers January to October.")),
    "What Changed": (["Landed Cost Bridge", "Every Product"], top("Estimated Duty Changed More Than Freight", "From January to October 2024 to the same months of 2026, estimated duty per kilogram changed more than freight for all twelve products.")
        + param(10, 108, 260, 54, 1) + param(275, 108, 130, 54, 5) + param(410, 108, 130, 54, 6) + legend(560, 108, 420, 54, "Landed Cost Bridge", b, "usr:c_Effect:nk")
        + ws(10, 164, 540, 600, "Landed Cost Bridge") + ws(555, 164, 635, 600, "Every Product")
        + note(768, 92, "Read This with Care", "Landed cost here is product value, freight, and estimated duty per kilogram, up to the first US port. It covers air and ocean imports. Country Mix is the effect of buying more from some countries and less from others. When 2026 is one of the years, both years cover January to October. A switch between air and ocean, or between kinds of goods, inside a country shows up in price and freight.")),
    "Air vs. Ocean": (["Air or Ocean", "Where Air Makes Sense"], top("Air Rarely Pays for Itself on Cost Alone", f"With the starting inputs, only {over:.1f}% of import value in the past 12 months was above its product's mark. The inputs are examples, so change them to match your own.")
        + param(10, 108, 260, 54, 1) + param(275, 108, 170, 54, 7) + param(450, 108, 240, 54, 8) + ws(10, 164, 700, 540, "Air or Ocean") + legend(10, 706, 700, 58, "Air or Ocean", o, "none:Series:nk", 2) + ws(715, 108, 475, 656, "Where Air Makes Sense")
        + note(768, 92, "Read This with Care", "Freight per kilogram was higher by air, but that isn't the price of switching a shipment, because air and ocean carry different goods. The break-even line is typical ocean freight plus the cost of holding goods for the extra days at sea. If a bar is missing, the mark is over $5,000. The comparison leaves out speed, shelf life, and the risk of running out. Few goods in the data are worth over $100 per kilogram, so treat high marks as rough. The past 12 months are November 2025 to October 2026.")),
    "Method and Limitations": (["Forecast Error"], top("Method and Limitations", "How the numbers were made, and what they can't tell you.")
        + text(10, 108, 1180, 150, bullets("How It Works", [
            "1. The data is monthly US imports of twelve everyday products by country and shipping method, from the Census Bureau.",
            "2. Freight includes insurance and other charges up to the first US port. It leaves out trucking, storage, and fees inside the country.",
            "3. Lines under 1,000 kilograms or $10,000, with no weight, or with charges that look like placeholders (under 0.1% of value) are left out.",
            "4. The bridge splits the change in landed cost into product price, freight, estimated duty, and country mix. The parts add up exactly.",
            "5. The typical air and ocean lines come from a regression that compares goods with the same value, product code, country, weight, and period.",
            "6. The budget uses a regression for air and the average of the last three months for ocean. Each was the better choice on earlier years, then checked on a test year."]))
        + ws(10, 262, 620, 460, "Forecast Error")
        + text(645, 262, 545, 240, bullets("Limitations", [
            "1. These are averages over all importers, not quotes for one shipment.",
            "2. The results are links, not causes.",
            "3. Estimated duty is not duty paid, and it leaves out refunds.",
            "4. Duty rates can change quickly. The latest month here is October 2026.",
            "5. Air and ocean carry different goods, so a simple comparison of the two overstates the gap for similar goods.",
            "6. The budget ranges aim to hold 80% of results. A shock like 2021 and 2022 could fall outside them.",
            "7. The Census Bureau revises its data, so past months can change."]))
        + text(645, 504, 545, 218, bullets("Related Work", [
            "Landed Cost Planner, to price your own shipment and compare countries and shipping methods: " + APP,
            "If the planner is asleep, click \"Yes, get this app back up!\" and give it a minute.",
            "Code, data, and findings: " + CODE,
            "Data: US Census Bureau, International Trade Data, Monthly Imports by Harmonized System code. Built December 31, 2026."]))
        + note(730, 80, "How Close Were the Forecasts?", f"In the test year, half of the air forecasts were within {tested.median_pct_error['Air']:.0f}% of the actual cost, and half of the ocean forecasts were within {tested.median_pct_error['Ocean']:.0f}%. The 80% ranges held {tested.pct_inside_80_range['Air']:.0f}% of air results and {tested.pct_inside_80_range['Ocean']:.0f}% of ocean results. Ocean gets less accurate further out. Air doesn't show a steady pattern.")),
}
DASH = "".join(f"<dashboard name={A(p)}><style /><size maxheight='{H}' maxwidth='{W}' minheight='{H}' minwidth='{W}' sizing-mode='fixed' /><zones><zone h='100000' id='4' type-v2='layout-basic' w='100000' x='0' y='0'>"
               f"{nav(p)}{body}{SOURCE}</zone></zones><simple-id uuid='{uid('db/' + p)}' /></dashboard>" for p, (_, body) in BODY.items())
ACTIONS = "".join(f"<action caption='Open the Landed Cost Planner {i}' name='[Action{i}]'><activation auto-clear='true' type='on-select' /><source dashboard={A(p)} type='sheet' worksheet='App Link' />"
                  f"<link caption='Open the Landed Cost Planner {i}' delimiter=',' escape='\\' expression='{APP}' include-null='true' multi-select='true' url-escape='true' /></action>" for i, p in enumerate(BODY, 1))


def page_window(i, page, on):
    views = "".join(f"<viewpoint name={A(n)}><zoom type='{'fit-width' if n == 'Largest Sources' else 'entire-view'}' /></viewpoint>" for n in on + ["App Link"])
    return f"<window class='dashboard'{' maximized=' + chr(39) + 'true' + chr(39) if i == FIRST else ''} name={A(page)}><viewpoints>{views}</viewpoints><active id='-1' /><simple-id uuid='{uid('win/' + page)}' /></window>"


def sheet_window(n):
    return (f"<window class='worksheet' hidden='true' name={A(n)}><cards><edge name='left'><strip size='160'><card type='pages' /><card type='filters' /><card type='marks' /></strip></edge><edge name='top'>"
            f"<strip size='2147483647'><card type='columns' /></strip><strip size='2147483647'><card type='rows' /></strip><strip size='31'><card type='title' /></strip></edge></cards><simple-id uuid='{uid('win/' + n)}' /></window>")


TWB = ("<?xml version='1.0' encoding='utf-8' ?>\n<workbook original-version='18.1' source-build='2024.1.0 (20241.24.0312.1557)' source-platform='win' version='18.1' xmlns:user='http://www.tableausoftware.com/xml/user'>\n"
       "<document-format-change-manifest><BasicButtonObject /><BasicButtonObjectTextSupport /><IntuitiveSorting /><IntuitiveSorting_SP2 /><SheetIdentifierTracking /><SortTagCleanup /><WindowsPersistSimpleIdentifiers /></document-format-change-manifest>"
       "<preferences><preference name='ui.encoding.shelf.height' value='24' /></preferences>\n<datasources>"
       f"<datasource hasconnection='false' inline='true' name='Parameters' version='18.1'><aliases enabled='yes' />{PARAMS}</datasource>{''.join(map(datasource, T))}</datasources>\n"
       f"<mapsources><mapsource name='Tableau' /></mapsources><actions>{ACTIONS}</actions><worksheets>{''.join(SHEETS.values())}</worksheets>\n<dashboards>{DASH}</dashboards>"
       f"<windows source-height='30'>{''.join(page_window(i, p, on) for i, (p, (on, _)) in enumerate(BODY.items()))}{''.join(map(sheet_window, SHEETS))}</windows></workbook>")
ET.fromstring(TWB)

if __name__ == "__main__":
    # Tableau Public only opens workbooks that hold extracts. Tableau made these from the same CSV files. If the data
    # changes, open the workbook without extracts, choose Regenerate the Extract for each source, and save them here.
    made_from = EXTRACTS / "made_from.json"
    files = {name: d.to_csv(index=False, lineterminator="\n").encode("utf-8") for name, d in T.items()}
    now_from = {name: hashlib.sha256(x).hexdigest() for name, x in files.items()}
    if "--new-extracts" in sys.argv:
        made_from.write_text(json.dumps(now_from, indent=1) + "\n", encoding="utf-8")
    old = {n for n in T if json.loads(made_from.read_text(encoding="utf-8")).get(n) != now_from[n]} if made_from.exists() else set(T)
    if old:
        print("No extract, or an old one, for:", ", ".join(sorted(old)))
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(OUT.stem + ".twb", TWB.encode("utf-8"))
        for name, x in files.items():
            z.writestr(f"Data/{name}.csv", x)
            if name not in old:
                z.write(EXTRACTS / f"{name}.hyper", f"Data/Extracts/{name}.hyper")
    print(FACTS)
    print(OUT.name, f"{OUT.stat().st_size / 1e6:.1f} MB")
