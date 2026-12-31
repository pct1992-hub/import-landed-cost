"""Checks on the finished report. Run with: py tests/test_report.py

Author: Peter Thompson
"""

import html
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PAGE = (ROOT / "report" / "report.html").read_text(encoding="utf-8")
BODY = re.search(r"<main.*?</main>", PAGE, re.S).group(0)
plain = lambda t: re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).replace("\u2212", "-").replace("\\$", "$").strip()
TEXT = plain(BODY)
FINDINGS = " ".join((ROOT / "docs" / f"part_{k}_findings.md").read_text(encoding="utf-8") for k in (1, 2, 3))
TABLES = {}
for part in re.split(r'<div id="tbl-', BODY)[1:]:
    block = re.search(r"<table.*?</table>", part, re.S).group(0)
    TABLES[part.split('"')[0]] = [[plain(c) for c in re.findall(r"<t[dh].*?</t[dh]>", row, re.S)] for row in re.findall(r"<tr.*?</tr>", block, re.S)]


def published(first_cell, heading):
    """The rows of the published findings table that has this heading in its first line."""
    lines = FINDINGS.splitlines()
    start = next(k for k, line in enumerate(lines) if line.startswith(f"| {first_cell} |") and heading in line)
    rows = []
    for line in lines[start:]:
        if not line.startswith("|"):
            break
        rows.append([c.strip().replace("**", "") for c in line.strip("|").split("|")])
    return [rows[0]] + rows[2:]


def test_tables_match_the_published_findings():
    bridge = published("Product", "Country Mix")
    assert TABLES["bridge"] == bridge
    assert TABLES["budget"] == published("Product", "Ocean | Air")
    assert TABLES["inputs"] == published("Extra Days at Sea", "10% a Year")
    exposure = [[r[0], r[1], r[2], r[5]] for r in published("Product", "Freight, Share of Landed Cost")]
    assert sorted(TABLES["exposure"][1:]) == sorted(exposure[1:])
    checks = [[c.replace("Extra: ", "") for c in r[:5]] for r in published("Run", "Air Times Ocean")]
    assert TABLES["checks"][1:] == checks[1:]
    test = published("Method", "Median Percent Error")
    assert [[r[0], *r[2:]] for r in TABLES["test"][1:]] == [[r[0], *r[2:]] for r in test[1:]]
    countries = published("Product Code", "Alternative")
    assert [r[1:] for r in TABLES["countries"][1:]] == [r[1:] for r in countries[1:]]


def test_freight_table_matches_the_data():
    d = pd.read_csv(ROOT / "data" / "processed" / "monthly.csv", keep_default_na=False, na_values=[""])
    d = d[d.month >= "2025-11-01"].groupby(["product", "method"])[["value", "weight_kg", "charges"]].sum()
    for product, code, ocean, ocean_share, air, air_share in TABLES["freight"][1:]:
        for method, per_kg, share in (("Ocean", ocean, ocean_share), ("Air", air, air_share)):
            r = d.loc[(product, method)]
            assert per_kg == f"${r.charges / r.weight_kg:.2f}" and share == f"{100 * r.charges / r.value:.1f}%"
    assert len(TABLES["freight"]) == 13


def test_main_statements_are_in_the_report():
    for words in ("for nine of the twelve products", "it was three", "from 18% below the forecast to 25% above it", "24% below to 64% above", "for ten of the twelve products",
                  "about $35 per kilogram (coffee) to $227 (pasta)", "Only 0.9% of import value", "38 of 171 alternatives", "from 1.6% of cleared value in January 2025 to 13.2% in October 2025",
                  "about $1.8 billion and estimated duty to about $2.7 billion", "not endorsed or certified by the Census Bureau"):
        assert words in TEXT, words


def test_summary_and_readme_match_the_findings():
    summary = (ROOT / "report" / "summary.html").read_text(encoding="utf-8")
    rows = [[plain(c) for c in re.findall(r"<t[dh].*?</t[dh]>", row, re.S)] for row in re.findall(r"<tr.*?</tr>", re.search(r"<table.*?</table>", summary, re.S).group(0), re.S)][1:]
    freight = {r[0]: r[1:] for r in published("Product", "Ocean | Air")[1:]}
    exposure = {r[0]: r for r in published("Product", "Freight, Share of Landed Cost")[1:]}
    assert len(rows) == 12
    for product, ocean, air, freight_share, duty_share, high_duty in rows:
        assert [ocean, air] == freight[product] and [freight_share, duty_share, high_duty] == [exposure[product][k] for k in (1, 2, 4)]
    text, readme = plain(re.search(r"<main.*?</main>", summary, re.S).group(0)), (ROOT / "README.md").read_text(encoding="utf-8")
    for words in ("nine of", "it was three", "ten of the twelve products", "$35 per kilogram (coffee) to $227 (pasta)", "not endorsed or certified by the Census Bureau"):
        assert words in text and words in readme, words
    for words in ("38 of 171", "25% above the forecast", "64% above", "20.3% in October 2025", "0.9% two months later"):
        assert words in text, words
    for words in ("18% below the forecast to 25% above it", "24% below to 64% above", "3.3 times", "13 times", "291,108 rows", "1,416 product-months"):
        assert words in readme, words
    assert all((ROOT / link).exists() for link in re.findall(r"\]\((?!http)([^)]+)\)", readme))
    assert "https://landed-cost-planner.streamlit.app" in readme[:600] and "\u2014" not in text + readme


def test_links_author_and_nothing_private():
    for link in ("https://landed-cost-planner.streamlit.app", "https://public.tableau.com/app/profile/peter.thompson3425/viz/ImportCostWatch/FreightCostOverTime"):
        assert f'href="{link}"' in BODY.split('id="recommendations"')[0]
    assert '<meta name="author" content="Peter Thompson">' in PAGE
    for name in ("report.html", "report.pdf", "summary.html", "summary.pdf"):
        content = (ROOT / "report" / name).read_bytes().lower()
        assert b"peter thompson" in content, name
        for word in (b"cl" + b"aude", b"anth" + b"ropic", b"c:\\users", b"file:///"):
            assert word not in content, (name, word)
    assert "\u2014" not in TEXT and all(re.search(r'alt="[^"]+"', i) for i in re.findall(r"<img[^>]+>", BODY))


if __name__ == "__main__":
    for name, check in list(globals().items()):
        if name.startswith("test_"):
            check()
            print("pass", name)
