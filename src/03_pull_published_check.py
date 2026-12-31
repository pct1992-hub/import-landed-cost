"""Compare October 2026 with figures the Census Bureau published in its monthly trade report.

Author: Peter Thompson

The FT-900 report, Exhibit 15 (not seasonally adjusted), groups goods by SITC, a different code
system. Two of its lines can be rebuilt from 4-digit product codes that include ours:
  Beverages                       = 2201 to 2206 and 2208
  Coffee, tea, cocoa, and spices  = all of chapters 09 and 18, and 2101
Source: https://www.census.gov/foreign-trade/Press-Release/ft900/ft900_2610.pdf
"""

import json

from census_api import RAW_DIR, fetch

MONTH = "2026-10"
PUBLISHED = {  # millions of dollars, imports, October 2026
    "Beverages": (2008, lambda c: c[:2] == "22" and c in {"2201", "2202", "2203", "2204", "2205", "2206", "2208"}),
    "Coffee, tea, cocoa, and spices": (2268, lambda c: c[:2] in {"09", "18"} or c == "2101"),
}

totals = {}
for chapter in ("09", "18", "21", "22"):
    name = f"published_check_{chapter}_{MONTH}"
    path = RAW_DIR / f"{name}.json"
    if not path.exists():
        fetch(name, {"get": "GEN_VAL_MO,CTY_CODE", "time": MONTH, "COMM_LVL": "HS4",
                     "I_COMMODITY": f"{chapter}*", "CTY_CODE": "-"})
    table = json.loads(path.read_text(encoding="utf-8"))
    for row in table[1:]:
        record = dict(zip(table[0], row))
        totals[record["I_COMMODITY"]] = int(record["GEN_VAL_MO"])

for line, (published, belongs) in PUBLISHED.items():
    ours = sum(v for c, v in totals.items() if belongs(c)) / 1e6
    print(f"{line}: published ${published:,}M, from the API ${ours:,.1f}M, gap ${ours - published:,.1f}M")
print({c: round(v / 1e6, 1) for c, v in sorted(totals.items())})
