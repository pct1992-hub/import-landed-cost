"""Landed Cost Planner: what it costs to bring twelve everyday products into the US by air and ocean.

Author: Peter Thompson

Loads saved results only. It never needs an API key or a database.
"""

import sys
from datetime import date
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))
import costs  # noqa: E402
import workbook  # noqa: E402

REPO = "https://github.com/pct1992-hub/import-landed-cost"
INK, MUTED, GRID = "#191919", "#666666", "#e4e4e4"
COLORS = {"Goods": "#9a9a9a", "Freight": "#257de0", "Estimated Duty": "#f47230", "Your Added Costs": "#00b894"}
MOVES = {"Raised the Cost": "#dc3c3d", "Lowered the Cost": "#257de0"}
CENSUS = "This product uses the Census Bureau Data API but is not endorsed or certified by the Census Bureau."
money = costs.money

st.set_page_config(page_title="Landed Cost Planner", page_icon="🚢", layout="wide")


@st.cache_data
def load():
    return costs.load()


data = load()
PRODUCTS = sorted(data["routes"].index.unique("product"))
COUNTRIES = sorted(set(data["routes"].index.unique("country")) | set(data["duty"].index.unique("country")))
MONTHS = {m: pd.Timestamp(m + "-01").strftime("%B %Y") for m in data["months"]}
version = st.session_state.setdefault("version", 0)


def key(name):
    """Widget keys change on reset, so every input goes back to its default."""
    return f"{name}_{version}"


def reset():
    st.session_state.version += 1


def text(s):
    """Streamlit reads paired dollar signs as math, so escape them."""
    return s.replace("$", r"\$")


def style(chart, height):
    return (chart.properties(height=height, width="container").configure_view(stroke=None)
            .configure_axis(labelColor=MUTED, titleColor=MUTED, gridColor=GRID, domainColor=GRID, tickColor=GRID, labelFontSize=12, titleFontSize=12, titleFontWeight="normal")
            .configure_legend(labelColor=INK, title=None, orient="top", labelFontSize=12, symbolType="square"))


def default_month():
    today = date.today()
    following = f"{today.year + today.month // 12}-{today.month % 12 + 1:02d}"
    return list(MONTHS).index(following) if following in MONTHS else (0 if following < min(MONTHS) else len(MONTHS) - 1)


st.title("Landed Cost Planner")
st.markdown(text(
    f"Estimate what it costs to bring an everyday product into the United States: freight, insurance, and duty, up to the first US port. "
    f"Based on US Census Bureau import data through **{data['about']['data_through']}**."))
st.caption("These are averages from public data, not a freight quote or customs advice. Confirm duty rates with a customs broker.")
buttons = st.columns([1, 1.4, 4])
buttons[0].button("Reset All Inputs", on_click=reset, width="stretch")
download = buttons[1].empty()

price_tab, compare_tab, change_tab = st.tabs(["Price a Shipment", "Compare Options", "What Changed"])

# ---------------------------------------------------------------- Price a Shipment
with price_tab:
    left, right = st.columns([1, 1.35], gap="large")
    with left:
        st.subheader("Your Shipment")
        product = st.selectbox("Product", PRODUCTS, PRODUCTS.index("Wine"), key=key("product"), help="The type of goods, grouped the way customs codes group them.")
        country = st.selectbox("Country of Origin", COUNTRIES, COUNTRIES.index("France"), key=key("country"), help="Where the goods were made, which may differ from where they ship from.")
        method = st.radio("Shipping Method", costs.METHODS, horizontal=True, key=key("method"), help="How the goods reach the United States. Truck and rail have no weight in the data, so they can't be priced here.")
        month = st.selectbox("Arrival Month", list(MONTHS), default_month(), format_func=MONTHS.get, key=key("month"), help="The month the goods arrive, up to 12 months past the latest data.")
        a, b = st.columns(2)
        weight = a.number_input("Weight (Kilograms)", 1.0, 1e9, 10000.0, 500.0, "%.0f", key=key("weight"), help="Total weight of the goods. The starting number is an example.")
        value = b.number_input("Value of Goods ($)", 1.0, 1e10, 60000.0, 1000.0, "%.0f", key=key("value"), help="What you pay for the goods, before freight and duty. The starting number is an example.")
        own_freight = st.toggle("I Have a Freight Quote", key=key("own_freight"), help="Use a real quote instead of the estimate.")
        quote = st.number_input("Quoted Freight ($)", 0.0, 1e9, 2000.0, 100.0, "%.0f", key=key("quote"), help="The total freight and insurance you were quoted.") if own_freight else None
        latest = costs.duty_rate(data, product, country)
        own_duty = st.toggle("Use My Own Duty Rate", key=key("own_duty"), help="Use a rate from your customs broker instead of the latest rate in the data.")
        typed_duty = st.number_input("Duty Rate (%)", 0.0, 500.0, 10.0, 0.5, "%.1f", key=key("duty"), help="Duty as a percent of the value of the goods.") if own_duty else None
        if not own_duty and latest:
            st.caption(f"Latest estimated duty rate for {product.lower()} from {country}: **{latest[0]:.1f}%** ({latest[1]}).")
        with st.expander("Other Costs, Days in Transit, and Holding Inventory"):
            st.caption("The public data has none of these. The three costs start at zero. The days and the holding cost are examples, so change them to match your own.")
            trucking = st.number_input("Trucking ($)", 0.0, 1e8, 0.0, 100.0, "%.0f", key=key("trucking"), help="The cost to move the goods from the US port to you.")
            broker = st.number_input("Customs Broker and Fees ($)", 0.0, 1e8, 0.0, 50.0, "%.0f", key=key("broker"), help="Broker charges and government fees, such as the harbor maintenance fee for ocean shipments.")
            warehouse = st.number_input("Warehouse ($)", 0.0, 1e8, 0.0, 100.0, "%.0f", key=key("warehouse"), help="The cost to store the goods after they arrive.")
            a, b = st.columns(2)
            days = {"Ocean": a.number_input("Days by Ocean (Example)", 0, 365, 30, key=key("days_ocean"), help="Days the goods spend traveling by ocean."),
                    "Air": b.number_input("Days by Air (Example)", 0, 365, 5, key=key("days_air"), help="Days the goods spend traveling by air.")}
            yearly = st.number_input("Yearly Cost of Holding Inventory (% of Value, Example)", 0.0, 100.0, 20.0, 1.0, "%.0f", key=key("yearly"), help="What it costs to have money tied up in goods for a year, including storage, insurance, and spoilage.")

    added = trucking + broker + warehouse
    duty_pct = typed_duty if own_duty else latest[0] if latest else None
    blocked, note = costs.notice(product, country)
    estimates = {m: None if blocked else costs.freight(data, product, country, m, month, value / weight) for m in costs.METHODS}
    results = {}
    for m, e in estimates.items():
        if blocked or duty_pct is None:
            continue
        if own_freight and m == method:
            total, low, high = quote, quote, quote
        elif e:
            total, low, high = (e[k] * weight for k in ("rate", "low", "high"))
        else:
            continue
        r = costs.landed(value, weight, total, duty_pct, added)
        results[m] = {**r, "freight": total, "freight_low": low, "freight_high": high, "low": r["total"] - total + low, "high": r["total"] - total + high,
                      "holding": costs.holding(value, yearly, days[m])}

    with right:
        st.subheader("Estimated Landed Cost")
        if note:
            st.warning(note)
        if not blocked and duty_pct is None:
            st.info(f"There is no recent duty rate for {product.lower()} from {country}. Turn on **Use My Own Duty Rate** to enter one.")
        if not blocked and not estimates[method] and not own_freight:
            st.info(f"There isn't enough data to estimate {method.lower()} freight for {product.lower()} from {country}. Turn on **I Have a Freight Quote** to enter one, or try the other method.")
        if method in results:
            r, e = results[method], estimates[method]
            a, b, c = st.columns(3)
            a.metric("Total", money(r["total"]))
            b.metric("Per Kilogram", money(r["per_kg"], True))
            c.metric("Freight per Kilogram", money(r["freight"] / weight, True))
            if own_freight:
                st.caption("Freight comes from your quote, so there is no range.")
            else:
                st.markdown(text(f"**Likely range: {money(r['low'])} to {money(r['high'])}.** Only freight varies in this range. In a test on the latest year, about 8 in 10 results fell inside ranges built this way."))
                st.caption(text(f"Freight is estimated at **{money(e['rate'], True)} per kilogram**, with a likely range of {money(e['low'], True)} to {money(e['high'], True)}. "
                                "The estimate doesn't change with shipment size, because the data only has monthly totals."))
                if e["unusual"]:
                    st.warning(text(f"{product} from {country} by {method.lower()} is usually worth about {money(e['usual_value_per_kg'], True)} per kilogram. "
                                    f"Yours is {money(value / weight, True)}, which is unusual, so treat this estimate as rough."))
            parts = pd.DataFrame({"part": list(r["parts"]), "dollars": list(r["parts"].values())})
            parts = parts[parts.dollars > 0].copy()
            parts["label"] = parts.dollars.map(money)
            parts["share"] = parts.dollars / r["total"]
            base = alt.Chart(parts).encode(y=alt.Y("part:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False, labelColor=INK, labelLimit=200)),
                                           tooltip=[alt.Tooltip("part:N", title="Part"), alt.Tooltip("label:N", title="Cost"), alt.Tooltip("share:Q", title="Share of Landed Cost", format=".1%")])
            top = parts.dollars.max()
            bars = base.mark_bar(size=20, cornerRadiusEnd=4).encode(x=alt.X("dollars:Q", title=None, axis=None, scale=alt.Scale(domain=[0, top * 1.4])),
                                                                   color=alt.Color("part:N", scale=alt.Scale(domain=list(COLORS), range=list(COLORS.values())), legend=None))
            labels = base.mark_text(align="left", dx=6, color=INK, fontSize=13).encode(x="dollars:Q", text="label:N")
            st.markdown("**What Makes It Up**")
            st.altair_chart(style(bars + labels, 170), theme=None, width="stretch")

        if results:
            st.markdown("**Air Next to Ocean**")
            show = lambda m, f: f(results[m]) if m in results else "Not enough data"
            rows = {"Freight per Kilogram": lambda x: money(x["freight"] / weight, True), "Freight": lambda x: money(x["freight"]),
                    "Likely Freight Range": lambda x: "Your quote" if x["freight_low"] == x["freight_high"] else f"{money(x['freight_low'])} to {money(x['freight_high'])}",
                    "Landed Cost": lambda x: money(x["total"]), "Cost of Holding Inventory in Transit": lambda x: money(x["holding"]),
                    "Landed Cost Plus Holding": lambda x: money(x["total"] + x["holding"])}
            st.table(pd.DataFrame({m: [show(m, f) for f in rows.values()] for m in costs.METHODS}, index=list(rows)))
            if len(results) == 2:
                gap = results["Air"]["freight"] - results["Ocean"]["freight"]
                saved = results["Ocean"]["holding"] - results["Air"]["holding"]
                words = f"Freight cost is {money(abs(gap))} {'higher' if gap >= 0 else 'lower'} by air at this value per kilogram. "
                words += f"The shorter trip saves {money(saved)} in holding cost. " if saved > 0 else ""
                even = None if own_freight else costs.air_break_even(data, product, country, month, yearly, days["Ocean"] - days["Air"])
                words += f"With these inputs, air makes sense on cost for goods worth more than about {money(even)} per kilogram. " if even else ""
                st.markdown(text(words + "Air and ocean carry different goods, so this gap is not the exact price of switching."))
            other = "Air" if method == "Ocean" else "Ocean"
            if other in results and estimates[other] and estimates[other]["unusual"]:
                st.caption(text(f"{product} from {country} by {other.lower()} is usually worth about {money(estimates[other]['usual_value_per_kg'], True)} per kilogram, so the {other.lower()} estimate is rough."))

# ---------------------------------------------------------------- Compare Options
with compare_tab:
    st.subheader("Compare Up to Four Options")
    st.markdown(text(f"Uses the product, weight, value, arrival month, and added costs from the first tab: **{product}**, {weight:,.0f} kilograms, {money(value)}, {MONTHS[month]}. "
                     "It assumes the goods cost the same from every country. Real prices and quality can differ."))
    routes = data["routes"].reset_index()
    sea = routes[(routes["product"] == product) & (routes.method == "Ocean") & (routes.country != country)].sort_values("kg_past_year", ascending=False).country.tolist()
    starts = [(country, method), (country, "Air" if method == "Ocean" else "Ocean"), (sea[0], "Ocean"), (sea[1], "Ocean")]
    picks = []
    for i, (box, (c0, m0)) in enumerate(zip(st.columns(4), starts), 1):
        # The key includes the first tab's choices, so new choices there bring fresh starting options here.
        tag = f"{i}_{product}_{country}_{method}"
        with box.container(border=True):
            on = st.checkbox(f"Option {i}", True, key=key(f"on_{tag}"), help="Include this option in the comparison.")
            c = st.selectbox("Country of Origin", COUNTRIES, COUNTRIES.index(c0), key=key(f"country_{tag}"), help="Where the goods were made.")
            m = st.selectbox("Shipping Method", costs.METHODS, costs.METHODS.index(m0), key=key(f"method_{tag}"), help="How the goods reach the United States.")
        if on:
            picks.append((f"{i}: {c}, {m}", c, m))
    st.markdown("**What If**")
    a, b = st.columns(2)
    freight_change = a.slider("Freight Up or Down (%)", -50, 100, 0, 5, key=key("freight_change"), help="Raises or lowers the freight estimate for every option.")
    duty_change = b.slider("Duty Rate Up or Down (Percentage Points)", -20, 50, 0, 1, key=key("duty_change"), help="Adds to or takes away from every option's duty rate. A rate never goes below zero.")
    compared, missing = [], []
    for name, c, m in picks:
        stop, told = costs.notice(product, c)
        e, d = costs.freight(data, product, c, m, month, value / weight), costs.duty_rate(data, product, c)
        if stop or not e or not d:
            missing.append(f"**{name}:** " + (told if stop else "not enough data to estimate freight." if not e else "no recent duty rate."))
            continue
        if told:
            missing.append(f"**{name}:** {told}")
        change = 1 + freight_change / 100
        r = costs.landed(value, weight, e["rate"] * weight * change, max(0, d[0] + duty_change), added)
        compared.append({"name": name, "rate": e["rate"], "duty": d[0], "low": r["total"] + (e["low"] - e["rate"]) * weight * change, "high": r["total"] + (e["high"] - e["rate"]) * weight * change, **r})
    for line in missing:
        st.info(line)
    if own_freight or own_duty:
        st.caption("This tab uses the estimates for every option, not the quote or duty rate you typed on the first tab, because those apply to one route.")
    if compared:
        best = min(compared, key=lambda r: r["total"])
        long = pd.DataFrame([{"option": r["name"], "part": p, "dollars": v, "order": i} for r in compared for i, (p, v) in enumerate(r["parts"].items()) if p != "Goods"])
        totals = long.groupby("option", sort=False).dollars.sum().reset_index()
        totals["label"] = totals.dollars.map(money)
        axis = alt.Y("option:N", sort=None, title=None, axis=alt.Axis(ticks=False, domain=False, labelColor=INK, labelLimit=220))
        used = [p for p in COLORS if p != "Goods" and (p != "Your Added Costs" or added > 0)]
        bars = alt.Chart(long).mark_bar(size=22, stroke="white", strokeWidth=2).encode(
            y=axis, x=alt.X("sum(dollars):Q", title=None, axis=alt.Axis(format="$,.0f", tickCount=5), scale=alt.Scale(domain=[0, max(totals.dollars.max() * 1.35, 1)])),
            color=alt.Color("part:N", scale=alt.Scale(domain=used, range=[COLORS[p] for p in used])), order="order:Q",
            tooltip=[alt.Tooltip("option:N", title="Option"), alt.Tooltip("part:N", title="Part"), alt.Tooltip("dollars:Q", title="Cost", format="$,.0f")])
        labels = alt.Chart(totals).mark_text(align="left", dx=6, color=INK, fontSize=13).encode(y=axis, x="dollars:Q", text="label:N")
        st.markdown("**Cost on Top of the Goods**")
        st.altair_chart(style(bars + labels, 60 + 46 * len(compared)), theme=None, width="stretch")
        st.table(pd.DataFrame({r["name"]: [money(r["parts"]["Freight"] / weight, True), f"{max(0, r['duty'] + duty_change):.1f}%", money(r["total"]), money(r["per_kg"], True), f"{money(r['low'])} to {money(r['high'])}"] for r in compared},
                              index=["Freight per Kilogram", "Duty Rate", "Landed Cost", "Landed Cost per Kilogram", "Likely Range"]))
        if len(compared) > 1:
            st.markdown(text(f"The lowest estimate is **{best['name'][3:]}** at {money(best['total'])}. Where the likely ranges overlap, freight alone may not settle the choice."))

# ---------------------------------------------------------------- What Changed
with change_tab:
    st.subheader("Why Landed Cost Changed Between Two Years")
    a, b, c = st.columns([2, 1, 1])
    which = a.selectbox("Product", PRODUCTS, PRODUCTS.index("Wine"), key=key("bridge_product"), help="The type of goods to look back at.")
    y0 = b.selectbox("From", range(2017, 2026), 7, key=key("from"), help="The earlier year.")
    y1 = c.selectbox("To", range(y0 + 1, 2027), 2026 - y0 - 1, key=key(f"to_{y0}"), help="The later year.")
    x = data["bridges"].query("product == @which and from_year == @y0 and to_year == @y1").iloc[0]
    parts = {"Product Price": x.price, "Freight": x.freight, "Estimated Duty": x.duty, "Country Mix": x.country_mix}
    if y1 == 2026:
        st.caption("The 2026 data runs through October, so this compares January to October of both years.")
    a, b, c = st.columns(3)
    a.metric(f"{y0} Landed Cost per Kilogram", money(x.start, True))
    b.metric(f"{y1} Landed Cost per Kilogram", money(x.end, True))
    signed = lambda v: ("+" if round(v, 2) > 0 else "") + money(round(v, 2) + 0.0, True)
    c.metric("Change", signed(x.end - x.start))
    at, rows = x.start, []
    for name, change in parts.items():
        rows.append({"part": name, "x0": at, "x1": at + change, "edge": max(at, at + change), "label": signed(change), "kind": list(MOVES)[0] if change >= 0 else list(MOVES)[1]})
        at += change
    names = [f"{y0}", *parts, f"{y1}"]
    ends = pd.DataFrame({"part": [names[0], names[-1]], "x0": [x.start, x.end], "label": [money(x.start, True), money(x.end, True)]})
    steps = pd.DataFrame(rows)
    low, high = min(steps[["x0", "x1"]].min().min(), x.end), max(steps.edge.max(), x.end)
    room = max(high - low, 0.02)
    where = alt.Y("part:N", sort=names, title=None, axis=alt.Axis(ticks=False, domain=False, labelColor=INK, labelLimit=200))
    across = alt.Scale(domain=[low - 0.08 * room, high + 0.42 * room], nice=False, zero=False)
    bars = alt.Chart(steps).mark_bar(size=20, cornerRadius=3).encode(
        y=where, x=alt.X("x0:Q", title="Dollars per kilogram", scale=across, axis=alt.Axis(format="$,.2f", tickCount=5)), x2="x1:Q",
        color=alt.Color("kind:N", scale=alt.Scale(domain=list(MOVES), range=list(MOVES.values()))), tooltip=[alt.Tooltip("part:N", title="Part"), alt.Tooltip("label:N", title="Change per Kilogram")])
    marks = alt.Chart(ends).mark_tick(thickness=4, size=26, color=INK).encode(y=where, x=alt.X("x0:Q", scale=across), tooltip=[alt.Tooltip("part:N", title="Year"), alt.Tooltip("label:N", title="Landed Cost")])
    step_labels = alt.Chart(steps).mark_text(align="left", dx=6, color=INK, fontSize=13).encode(y=where, x=alt.X("edge:Q", scale=across), text="label:N")
    end_labels = alt.Chart(ends).mark_text(align="left", dx=8, color=INK, fontSize=13, fontWeight="bold").encode(y=where, x=alt.X("x0:Q", scale=across), text="label:N")
    st.altair_chart(style(bars + marks + step_labels + end_labels, 280), theme=None, width="stretch")
    largest = max(parts, key=lambda k: abs(parts[k]))
    st.markdown(text(f"The largest part of the change was **{largest.lower()}** ({signed(parts[largest])} per kilogram). The four parts add up to the total change. The axis doesn't start at zero, so the smaller parts can be seen."))
    st.caption("Covers air and ocean imports only. Country mix is the effect of buying more from some countries and less from others. Estimated duty is not duty paid and leaves out refunds.")

# ---------------------------------------------------------------- Excel Download
def excel():
    m_ = {"Ocean": "B", "Air": "C"}
    gap = "Not enough data"
    get = lambda f: [f(m) if m in results else gap for m in costs.METHODS]
    rows = [[("Price a Shipment", "title")], ["Change the blue numbers. Every total is a formula and updates by itself."], [], [("Inputs", "header")],
            ["Product", product], ["Country of Origin", country], ["Arrival Month", MONTHS[month]],
            ["Weight (Kilograms)", (weight, "input_number")], ["Value of Goods", (value, "input_money")], ["Duty Rate", (duty_pct / 100, "input_percent")],
            ["Trucking", (trucking, "input_money")], ["Customs Broker and Fees", (broker, "input_money")], ["Warehouse", (warehouse, "input_money")],
            ["Yearly Cost of Holding Inventory (Example)", (yearly / 100, "input_percent")], [],
            [("Estimate", "header"), ("Ocean", "header"), ("Air", "header")],
            ["Freight per Kilogram", *get(lambda m: (results[m]["freight"] / weight, "input_money_kg"))],
            ["Freight per Kilogram, Low End", *get(lambda m: (results[m]["freight_low"] / weight, "input_money_kg"))],
            ["Freight per Kilogram, High End", *get(lambda m: (results[m]["freight_high"] / weight, "input_money_kg"))],
            ["Days in Transit (Example)", *[(days[m], "input_number") for m in costs.METHODS]],
            ["Goods", *get(lambda m: ("=$B$9", "money", value))],
            ["Freight", *get(lambda m: (f"={m_[m]}17*$B$8", "money", results[m]["freight"]))],
            ["Estimated Duty", *get(lambda m: ("=$B$9*$B$10", "money", results[m]["parts"]["Estimated Duty"]))],
            ["Your Added Costs", *get(lambda m: ("=SUM($B$11:$B$13)", "money", added))],
            [("Landed Cost", "header"), *get(lambda m: (f"=SUM({m_[m]}21:{m_[m]}24)", "total", results[m]["total"]))],
            ["Landed Cost per Kilogram", *get(lambda m: (f"={m_[m]}25/$B$8", "money_kg", results[m]["per_kg"]))],
            ["Landed Cost, Low End", *get(lambda m: (f"={m_[m]}25+({m_[m]}18-{m_[m]}17)*$B$8", "money", results[m]["low"]))],
            ["Landed Cost, High End", *get(lambda m: (f"={m_[m]}25+({m_[m]}19-{m_[m]}17)*$B$8", "money", results[m]["high"]))],
            ["Cost of Holding Inventory in Transit", *get(lambda m: (f"=$B$9*$B$14*{m_[m]}20/365", "money", results[m]["holding"]))],
            [("Landed Cost Plus Holding", "header"), *get(lambda m: (f"={m_[m]}25+{m_[m]}29", "total", results[m]["total"] + results[m]["holding"]))]]
    sheets = [("Price a Shipment", rows, [44, 22, 18])]
    if compared:
        first = "'Price a Shipment'!"
        table = [[("Compare Options", "title")], ["Uses the weight, value, and added costs from the first sheet."], [],
                 ["Freight Up or Down", (freight_change / 100, "input_percent")], ["Duty Rate Up or Down, in Percentage Points", (duty_change / 100, "input_percent")], [],
                 [(h, "header") for h in ("Option", "Freight per Kilogram", "Duty Rate", "Freight", "Estimated Duty", "Landed Cost", "Landed Cost per Kilogram")]]
        for n, r in enumerate(compared, 8):
            table.append([r["name"], (r["rate"], "input_money_kg"), (r["duty"] / 100, "input_percent"), (f"=B{n}*(1+$B$4)*{first}$B$8", "money", r["parts"]["Freight"]),
                          (f"=MAX(0,C{n}+$B$5)*{first}$B$9", "money", r["parts"]["Estimated Duty"]), (f"={first}$B$9+D{n}+E{n}+SUM({first}$B$11:$B$13)", "total", r["total"]), (f"=F{n}/{first}$B$8", "money_kg", r["per_kg"])])
        sheets.append(("Compare Options", table, [42, 20, 12, 14, 16, 16, 24]))
    about = ["Landed Cost Planner, by Peter Thompson", f"Data: US Census Bureau imports through {data['about']['data_through']}.", CENSUS,
             "These are averages from public data, not a freight quote or customs advice. Confirm duty rates with a customs broker.",
             "Freight includes insurance and other charges up to the first US port. Estimated duty is not duty paid.", *([note] if note else []), REPO]
    sheets.append(("About", [[("About This File", "title")], [], *[[(line, "wrap")] for line in about]], [100]))
    return workbook.build(sheets)


if results:
    download.download_button("Download as Excel", excel(), "landed_cost_planner.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", on_click="ignore", width="stretch")

st.divider()
st.markdown(f"**About This App.** By Peter Thompson. Covers twelve products by air and ocean. Read the [findings and code on GitHub]({REPO}).")
st.caption(f"Tariff rules change often. Duty rates here are estimates from August to October 2026, or October 2026 for Canada, and leave out refunds. "
           f"The [tariff timeline]({REPO}/blob/main/docs/tariff_timeline.md) was last checked December 31, 2026. Goods from Canada and Mexico mostly come by truck and rail, which this app can't price.")
st.caption(CENSUS)
