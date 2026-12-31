"""Small, careful requests to the Census Bureau's monthly import data.

Author: Peter Thompson

Every request is checked before it is trusted, the raw response is saved, and
one line is added to data/raw/pull_log.csv. The API key is read from .env and
is never printed, logged, or saved.
"""

import csv
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
LOG_FILE = RAW_DIR / "pull_log.csv"
URL = "https://api.census.gov/data/timeseries/intltrade/imports/hs"

COLUMNS = [
    "I_COMMODITY", "I_COMMODITY_SDESC", "CTY_CODE", "CTY_NAME",
    "GEN_VAL_MO", "GEN_CHA_MO",
    "AIR_VAL_MO", "AIR_WGT_MO", "AIR_CHA_MO",
    "VES_VAL_MO", "VES_WGT_MO", "VES_CHA_MO",
    "CNT_VAL_MO", "CNT_WGT_MO", "CNT_CHA_MO",
    "CON_VAL_MO", "CON_CHA_MO", "DUT_VAL_MO", "CAL_DUT_MO",
    "LAST_UPDATE",
]


class CensusError(RuntimeError):
    """A request that did not return usable data."""


def read_key():
    """Return the key from the CENSUS_API_KEY setting or the .env file."""
    key = os.environ.get("CENSUS_API_KEY", "").strip()
    env_file = ROOT / ".env"
    if not key and env_file.exists():
        for line in env_file.read_text(encoding="utf-8-sig").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == "CENSUS_API_KEY":
                key = value.strip().strip("\"'")
    if not key:
        raise CensusError("No API key yet. Paste it after CENSUS_API_KEY= in the .env file and save.")
    return key


def write_log(name, params, status, rows, note):
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    is_new = not LOG_FILE.exists()
    with LOG_FILE.open("a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if is_new:
            writer.writerow(["pulled_at_utc", "file", "request", "status", "rows", "note"])
        request = "&".join(f"{k}={v}" for k, v in params.items() if k != "get")
        pulled = datetime.now(timezone.utc).isoformat(timespec="seconds")
        writer.writerow([pulled, name, request, status, rows, note])


def check_response(response):
    """Return the table in a response, or raise CensusError saying what went wrong."""
    if response.status_code == 204:
        raise CensusError("Empty response: no data for this request, or the month is not out yet.")
    if response.is_redirect or "html" in response.headers.get("Content-Type", "").lower():
        raise CensusError("Got a web page instead of data. The key is missing, wrong, or not activated.")
    if response.status_code != 200:
        raise CensusError(f"The API answered with status {response.status_code}.")
    try:
        table = response.json()
    except ValueError:
        raise CensusError("The response was not valid data.") from None
    if not isinstance(table, list) or len(table) < 2:
        raise CensusError("The response had headings but no rows.")
    if any(len(row) != len(table[0]) for row in table):
        raise CensusError("Some rows have a different number of columns than the headings.")
    return table


def fetch(name, params, key=None, tries=4):
    """Make one request, save the raw response as <name>.json, and return rows as dictionaries."""
    key = key or read_key()
    for attempt in range(1, tries + 1):
        try:
            response = requests.get(URL, params={**params, "key": key}, timeout=90, allow_redirects=False)
        except requests.RequestException as error:
            # The error text can contain the full address with the key, so keep only its type.
            problem = type(error).__name__
        else:
            if response.status_code < 500 and response.status_code != 429:
                break
            problem = f"status {response.status_code}"
        if attempt == tries:
            write_log(name, params, "failed", 0, problem)
            raise CensusError(f"No usable answer after {tries} tries ({problem}).")
        time.sleep(2 ** attempt)

    try:
        table = check_response(response)
    except CensusError as error:
        write_log(name, params, "failed", 0, str(error))
        raise

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / f"{name}.json").write_text(json.dumps(table), encoding="utf-8")
    write_log(name, params, "ok", len(table) - 1, "")
    # A column used both as a filter and in "get" comes back twice with the same values.
    return [dict(zip(table[0], row)) for row in table[1:]]
