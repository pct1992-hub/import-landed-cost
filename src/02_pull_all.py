"""Pull all twelve products, January 2017 through October 2026, one product and year at a time.

Author: Peter Thompson

Three sets of files go to data/raw:
  detail_<product>_<year>   product (6-digit) by country by month: the analysis data
  control_<product>         the Census Bureau's own all-country total for the product, each month
  mixed_<product>_2026-10   one month with nothing filtered out, to show how totals mix with details

Files that already exist are skipped, so the script can be stopped and run again.
Add product codes to pull only those: py src/02_pull_all.py 2204 2208
"""

import sys
import time

from census_api import COLUMNS, RAW_DIR, CensusError, fetch

PRODUCTS = {
    "0901": "Coffee", "1509": "Olive Oil", "0406": "Cheese", "1902": "Pasta",
    "1806": "Chocolate", "1704": "Sugar Candy and Gum", "2204": "Wine", "2208": "Spirits",
    "2009": "Juice", "2202": "Soft Drinks and Other", "3304": "Beauty and Skin Care",
    "3401": "Soap and Body Wash",
}
FIRST_YEAR, LAST_YEAR, LAST_MONTH = 2017, 2026, "2026-10"
MEASURES = [c for c in COLUMNS if c.endswith("_MO")]


def jobs():
    for code in sys.argv[1:] or PRODUCTS:
        for year in range(FIRST_YEAR, LAST_YEAR + 1):
            end = LAST_MONTH if year == LAST_YEAR else f"{year}-12"
            yield f"detail_{code}_{year}", {
                "get": ",".join(COLUMNS), "time": f"from {year}-01 to {end}",
                "COMM_LVL": "HS6", "I_COMMODITY": f"{code}*",
                "SUMMARY_LVL": "DET", "SUMMARY_LVL2": "HSCY",
            }
        yield f"control_{code}", {
            "get": ",".join(["CTY_CODE", "CTY_NAME"] + MEASURES),
            "time": f"from {FIRST_YEAR}-01 to {LAST_MONTH}",
            "COMM_LVL": "HS4", "I_COMMODITY": code, "CTY_CODE": "-",
        }
        yield f"mixed_{code}_{LAST_MONTH}", {
            "get": ",".join(["I_COMMODITY", "COMM_LVL", "SUMMARY_LVL", "SUMMARY_LVL2",
                             "CTY_CODE", "CTY_NAME", "GEN_VAL_MO"]),
            "time": LAST_MONTH, "I_COMMODITY": f"{code}*",
        }


failed = []
for name, params in jobs():
    if (RAW_DIR / f"{name}.json").exists():
        continue
    try:
        print(f"{name}: {len(fetch(name, params))} rows", flush=True)
    except CensusError as error:
        failed.append(name)
        print(f"{name}: FAILED. {error}", flush=True)
    time.sleep(0.3)

print(f"Finished. {len(list(RAW_DIR.glob('detail_*.json')))} of {len(PRODUCTS) * 10} detail files are saved.")
if failed:
    raise SystemExit("Failed: " + ", ".join(failed))
