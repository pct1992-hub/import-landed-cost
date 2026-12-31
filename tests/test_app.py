"""Checks on the Landed Cost Planner app. Run with: py tests/test_app.py

Author: Peter Thompson
"""

import io
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "app"))
import costs  # noqa: E402
import workbook  # noqa: E402

data = costs.load()


def start():
    at = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=30).run()
    assert not at.exception, at.exception
    return at


def words(at):
    return " ".join(str(x.value) for kind in ("markdown", "info", "warning", "caption") for x in getattr(at, kind))


def test_default_shipment_matches_a_hand_calculation():
    r = data["routes"].loc[("Wine", "France", "Ocean")]
    rate = r["2027-01"] * (6 / r.value_per_kg) ** data["about"]["slope"]["Ocean"]
    duty = data["duty"].loc[("Wine", "France")].duty_rate_pct
    f = costs.freight(data, "Wine", "France", "Ocean", "2027-01", 6)
    assert np.isclose(f["rate"], rate)
    x = costs.landed(60000, 10000, f["rate"] * 10000, duty, 500)
    assert np.isclose(x["total"], 60000 + rate * 10000 + 600 * duty + 500) and np.isclose(x["per_kg"], x["total"] / 10000)
    assert np.isclose(costs.holding(60000, 20, 30), 60000 * 0.2 * 30 / 365)


def test_air_break_even_balances():
    v = costs.air_break_even(data, "Wine", "France", "2027-01", 20, 25)
    o, a = (costs.freight(data, "Wine", "France", m, "2027-01", v)["rate"] for m in costs.METHODS)
    assert np.isclose(a - o, costs.holding(v, 20, 25), rtol=0.01)


def test_every_page_loads_and_no_number_shows_without_data():
    at = start()
    assert len(at.metric) == 6 and len(at.tabs) == 3
    at.selectbox(key="country_0").set_value("Canada").run()
    assert not at.exception and "barred from import since September 29, 2026" in words(at) and len(at.metric) == 3
    at.selectbox(key="product_0").set_value("Pasta").run()
    at.selectbox(key="country_0").set_value("Egypt").run()
    at.radio(key="method_0").set_value("Air").run()
    assert not at.exception and "isn't enough data to estimate air freight" in words(at) and len(at.metric) == 3


def test_quote_duty_and_added_costs_flow_through():
    at = start()
    at.toggle(key="own_freight_0").set_value(True).run()
    at.number_input(key="quote_0").set_value(3000.0).run()
    at.toggle(key="own_duty_0").set_value(True).run()
    at.number_input(key="duty_0").set_value(5.0).run()
    at.number_input(key="trucking_0").set_value(700.0).run()
    assert not at.exception and at.metric[0].value == "$66,700" and at.metric[1].value == "$6.67"


def test_reset_restores_every_default():
    at = start()
    before = [m.value for m in at.metric]
    at.number_input(key="weight_0").set_value(500.0).run()
    at.selectbox(key="product_0").set_value("Coffee").run()
    at.slider(key="freight_change_0").set_value(50).run()
    assert [m.value for m in at.metric] != before
    at.button[0].click().run()
    assert not at.exception and [m.value for m in at.metric] == before
    assert at.selectbox(key="product_1").value == "Wine" and at.slider(key="freight_change_1").value == 0


def test_every_product_works_in_all_three_tabs():
    at = start()
    for p in sorted(data["routes"].index.unique("product")):
        at.selectbox(key="product_0").set_value(p)
        at.selectbox(key="bridge_product_0").set_value(p).run()
        assert not at.exception, (p, at.exception)


def test_bridges_add_up():
    b = data["bridges"]
    assert len(b) == 540 and np.allclose(b.start + b.price + b.freight + b.duty + b.country_mix, b.end, atol=3e-4)


def test_workbook_is_valid_and_names_only_the_author():
    f = workbook.build([("One", [["A & B", (2.0, "money")], ["x", ("=B1*2", "money", 4.0)]], [10, 10])])
    z = zipfile.ZipFile(io.BytesIO(f))
    assert z.testzip() is None and "<f>B1*2</f><v>4.0</v>" in z.read("xl/worksheets/sheet1.xml").decode()
    assert re.search("<dc:creator>(.*?)</dc:creator>", z.read("docProps/core.xml").decode()).group(1) == "Peter Thompson"


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("pass", name)
