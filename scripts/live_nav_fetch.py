"""Day 1 - fetch live NAV history from mfapi.in and save it as raw CSV files.

Usage (from the project root):
    python scripts/live_nav_fetch.py

Fetches HDFC Top 100 Direct (125497) plus the 5 key bluechip schemes and writes one
CSV per scheme to data/raw/live_nav_<code>_<slug>.csv
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
import requests

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"

API_URL = "https://api.mfapi.in/mf/{code}"

SCHEMES = {
    "125497": "hdfc_top100_direct",
    "119551": "sbi_bluechip",
    "120503": "icici_bluechip",
    "118632": "nippon_large_cap",
    "119092": "axis_bluechip",
    "120841": "kotak_bluechip",
}


def fetch_scheme(code: str, retries: int = 3, timeout: int = 30) -> dict:
    """GET the JSON payload for one scheme, retrying on transient failures."""
    last_error: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(API_URL.format(code=code), timeout=timeout)
            resp.raise_for_status()
            return resp.json()
        except (requests.RequestException, ValueError) as exc:
            last_error = exc
            print(f"  attempt {attempt}/{retries} failed for {code}: {exc}")
            time.sleep(2 * attempt)
    raise RuntimeError(f"could not fetch scheme {code}") from last_error


def parse_payload(code: str, payload: dict) -> pd.DataFrame:
    """Turn the mfapi.in JSON ({"meta": {...}, "data": [{"date", "nav"}]}) into a tidy frame."""
    meta = payload.get("meta", {})
    df = pd.DataFrame(payload.get("data", []))
    if df.empty:
        raise ValueError(f"no NAV rows returned for {code}")
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y", errors="coerce")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["date", "nav"]).sort_values("date").reset_index(drop=True)
    df.insert(0, "amfi_code", str(meta.get("scheme_code", code)))
    df.insert(1, "scheme_name", meta.get("scheme_name", ""))
    return df


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    failures = 0
    for code, slug in SCHEMES.items():
        print(f"Fetching {code} ({slug}) ...")
        try:
            df = parse_payload(code, fetch_scheme(code))
        except (RuntimeError, ValueError) as exc:
            print(f"  [skipped] {exc}")
            failures += 1
            continue
        out = RAW_DIR / f"live_nav_{code}_{slug}.csv"
        df.to_csv(out, index=False)
        print(f"  saved {len(df):,} rows ({df['date'].min():%Y-%m-%d} to {df['date'].max():%Y-%m-%d}) -> {out.name}")
        time.sleep(0.5)  # be polite to the free API
    print(f"\nDone: {len(SCHEMES) - failures}/{len(SCHEMES)} schemes saved.")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
