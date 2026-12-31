"""First look: wine (heading 2204), every country, one month, 6-digit codes.

Author: Peter Thompson
"""

from census_api import COLUMNS, CensusError, fetch

MONTH = "2026-10"
MONEY = ["GEN_VAL_MO", "GEN_CHA_MO", "AIR_VAL_MO", "VES_VAL_MO", "CNT_VAL_MO", "CON_VAL_MO", "CAL_DUT_MO"]

try:
    rows = fetch(
        f"first_look_2204_{MONTH}",
        {
            "get": ",".join(COLUMNS),
            "time": MONTH,
            "COMM_LVL": "HS6",
            "I_COMMODITY": "2204*",
            "SUMMARY_LVL": "DET",
            "SUMMARY_LVL2": "HSCY",
        },
    )
except CensusError as error:
    raise SystemExit(f"Stopped: {error}")

print(f"{len(rows)} rows, {len({r['CTY_CODE'] for r in rows})} country codes, "
      f"{len({r['I_COMMODITY'] for r in rows})} product codes")
print("Total rows still mixed in:", sum(not r["CTY_CODE"].isdigit() for r in rows))
for column in MONEY:
    print(f"{column:<12}{sum(int(r[column] or 0) for r in rows if r['CTY_CODE'].isdigit()):>16,}")
for row in sorted(rows, key=lambda r: -int(r["GEN_VAL_MO"] or 0))[:5]:
    print(row)
