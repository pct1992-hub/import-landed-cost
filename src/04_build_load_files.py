"""Turn the saved raw responses into three flat files that PostgreSQL can load.

Author: Peter Thompson

Nothing is filtered, fixed, or added up here. Each row keeps the name of the raw file it came
from and the time it was downloaded.
"""

import csv
import json

from census_api import COLUMNS, LOG_FILE, RAW_DIR, ROOT

LOAD_DIR = ROOT / "data" / "load"
MEASURES = [c for c in COLUMNS if c.endswith("_MO")]
FILES = {
    "detail": ["I_COMMODITY", "I_COMMODITY_SDESC", "CTY_CODE", "CTY_NAME", "time"] + MEASURES + ["LAST_UPDATE"],
    "control": ["I_COMMODITY", "CTY_CODE", "CTY_NAME", "time"] + MEASURES,
    "mixed": ["I_COMMODITY", "COMM_LVL", "SUMMARY_LVL", "SUMMARY_LVL2", "CTY_CODE", "CTY_NAME", "time", "GEN_VAL_MO"],
}

with LOG_FILE.open(encoding="utf-8") as f:
    pulled_at = {r["file"]: r["pulled_at_utc"] for r in csv.DictReader(f) if r["status"] == "ok"}

LOAD_DIR.mkdir(parents=True, exist_ok=True)
for kind, columns in FILES.items():
    count = 0
    with (LOAD_DIR / f"{kind}.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([c.lower() for c in columns] + ["source_file", "pulled_at"])
        for path in sorted(RAW_DIR.glob(f"{kind}_*.json")):
            table = json.loads(path.read_text(encoding="utf-8"))
            for row in table[1:]:
                record = dict(zip(table[0], row))
                writer.writerow([record[c] for c in columns] + [path.stem, pulled_at[path.stem]])
                count += 1
    print(f"{kind}.csv: {count:,} rows")
