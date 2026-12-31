"""Checks on the Tableau workbook against the published results. Run with: py tests/test_workbook.py

Author: Peter Thompson
"""

import hashlib
import io
import itertools
import json
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "data" / "processed" / "results"
BOOK = zipfile.ZipFile(ROOT / "dashboard" / "import_cost_watch.twbx")
XML = BOOK.read("import_cost_watch.twb").decode("utf-8")
table = lambda name: pd.read_csv(io.BytesIO(BOOK.read(f"Data/{name}.csv")), keep_default_na=False)


def test_budget_matches_the_findings():
    mine = table("budget").set_index(["Product", "Method"])[["Forecast", "Low", "High"]].astype(float)
    theirs = pd.read_csv(RESULTS / "freight_budget.csv").query("enough_data").set_index(["product", "method"])[["forecast", "low_80", "high_80"]]
    assert len(mine) == len(theirs) == 20 and np.allclose(mine, theirs.loc[mine.index], atol=1e-4)


def test_break_even_marks_match_the_findings():
    m, theirs = table("marks"), pd.read_csv(RESULTS / "air_break_even.csv").set_index("product").break_even_value_per_kg
    mine = m[m["Extra Air Freight"] <= m["Value per Kilogram"] * 0.20 * 25 / 365].groupby("Product")["Value per Kilogram"].min()
    assert len(mine) == 12 and np.allclose(mine, theirs.loc[mine.index], atol=0.02)


def test_bridge_matches_the_findings():
    b, theirs = table("bridge"), pd.read_csv(RESULTS / "landed_cost_bridge.csv").query("periods == '2019 to 2022'").set_index("product")
    w = b[(b["From Year"] == 2019) & (b["To Year"] == 2022)].pivot(index="Product", columns="Part", values="Amount")
    columns = {"Starting Landed Cost": "start", "Product Price": "price", "Freight": "freight", "Estimated Duty": "duty", "Country Mix": "country_mix", "Ending Landed Cost": "end"}
    assert len(w) == 12 and all(np.allclose(w[a], theirs.loc[w.index, c], atol=1e-4) for a, c in columns.items())


def test_extracts_were_made_from_the_tables_in_the_workbook():
    made_from = json.loads((ROOT / "dashboard" / "extracts" / "made_from.json").read_text(encoding="utf-8"))
    names = set(BOOK.namelist())
    assert len(made_from) == 8
    for name, sha in made_from.items():
        assert hashlib.sha256(BOOK.read(f"Data/{name}.csv")).hexdigest() == sha and f"Data/Extracts/{name}.hyper" in names, name


def test_nothing_overlaps_on_any_page():
    pages = re.findall(r"<dashboard .*?</dashboard>", XML, re.S)
    assert len(pages) == 5
    for page in pages:
        boxes = [{k: int(v) for k, v in re.findall(r"\b([xywh])='(\d+)'", zone)} for zone in re.findall(r"<zone ([^>]*)>", page)]
        boxes = [b for b in boxes if b["w"] < 99000 or b["h"] < 99000]
        for a, b in itertools.combinations(boxes, 2):
            assert a["x"] + a["w"] <= b["x"] or b["x"] + b["w"] <= a["x"] or a["y"] + a["h"] <= b["y"] or b["y"] + b["h"] <= a["y"], (a, b)


def test_the_app_is_linked_and_nothing_private_is_inside():
    assert "https://landed-cost-planner.streamlit.app" in XML and "By Peter Thompson." in XML
    for name in BOOK.namelist():
        assert not re.search(rb"[A-Za-z]:[\\/]Users|AppData|OneDrive", BOOK.read(name), re.I), name


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
            print("pass", name)
