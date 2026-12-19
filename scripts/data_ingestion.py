"""Day 1 - load the 10 provided CSV datasets, profile them and validate AMFI codes.

Usage (from the project root):
    python scripts/data_ingestion.py              # read CSVs already in data/raw/
    python scripts/data_ingestion.py --download   # fetch any missing CSVs first

Outputs:
    reports/data_quality_summary.txt   short data quality report
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_DIR = BASE_DIR / "reports"

URL_ROOT = "https://assets.validstep.com/workspace/shared-datasets/3430cd3b-bd90-492f-8c47-7d03c166b37c/"

# local file name -> remote file name (only used with --download)
DATASETS = {
    "01_fund_master.csv": "1788499983024-b042c300-01_fund_master.csv",
    "02_nav_history.csv": "1788499983331-4389156d-02_nav_history.csv",
    "03_aum_by_fund_house.csv": "1788499984134-b0cbf625-03_aum_by_fund_house.csv",
    "04_monthly_sip_inflows.csv": "1788499984405-d702a6c6-04_monthly_sip_inflows.csv",
    "05_category_inflows.csv": "1788499984721-4b860901-05_category_inflows.csv",
    "06_industry_folio_count.csv": "1788499985036-da4a0c4a-06_industry_folio_count.csv",
    "07_scheme_performance.csv": "1788499985420-bb134abf-07_scheme_performance.csv",
    "08_investor_transactions.csv": "1788499980509-304c1255-08_investor_transactions.csv",
    "09_portfolio_holdings.csv": "1788499982117-e3d6ab98-09_portfolio_holdings.csv",
    "10_benchmark_indices.csv": "1788499982615-f9647ab2-10_benchmark_indices.csv",
}

# columns that hold dates, per dataset (parsed only if present)
DATE_COLUMNS = {
    "01_fund_master.csv": ["launch_date"],
    "02_nav_history.csv": ["date"],
    "08_investor_transactions.csv": ["transaction_date"],
}


def download_missing() -> None:
    """Download any dataset not already present in data/raw/."""
    import requests

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    for local, remote in DATASETS.items():
        target = RAW_DIR / local
        if target.exists() and target.stat().st_size > 0:
            continue
        print(f"Downloading {local} ...")
        resp = requests.get(URL_ROOT + remote, timeout=120)
        resp.raise_for_status()
        target.write_bytes(resp.content)


def load_all() -> dict[str, pd.DataFrame]:
    """Read every dataset into a DataFrame keyed by file name."""
    frames: dict[str, pd.DataFrame] = {}
    for name in DATASETS:
        path = RAW_DIR / name
        if not path.exists():
            print(f"[missing] {path} - put the CSV in data/raw/ or run with --download")
            continue
        # keep AMFI codes as text so leading zeros / joins behave
        dtype = {"amfi_code": str} if name != "03_aum_by_fund_house.csv" else None
        try:
            frames[name] = pd.read_csv(path, dtype=dtype)
        except (pd.errors.ParserError, UnicodeDecodeError) as exc:
            print(f"[error] could not parse {name}: {exc}")
    return frames


def profile(name: str, df: pd.DataFrame) -> list[str]:
    """Print shape/dtypes/head for a dataset and return a list of anomalies."""
    print("=" * 78)
    print(f"{name}")
    print("=" * 78)
    print("shape:", df.shape)
    print("\ndtypes:")
    print(df.dtypes.to_string())
    print("\nhead:")
    print(df.head().to_string())
    print()

    issues: list[str] = []

    nulls = df.isna().sum()
    for col, n in nulls[nulls > 0].items():
        issues.append(f"{name}: column '{col}' has {n} missing values")

    dupes = int(df.duplicated().sum())
    if dupes:
        issues.append(f"{name}: {dupes} fully duplicated rows")

    for col in DATE_COLUMNS.get(name, []):
        if col in df.columns:
            parsed = pd.to_datetime(df[col], errors="coerce")
            bad = int(parsed.isna().sum() - df[col].isna().sum())
            if bad:
                issues.append(f"{name}: {bad} unparseable values in date column '{col}'")

    if name == "02_nav_history.csv":
        if (df["nav"] <= 0).any():
            issues.append(f"{name}: {(df['nav'] <= 0).sum()} rows with NAV <= 0")
        key_dupes = int(df.duplicated(["amfi_code", "date"]).sum())
        if key_dupes:
            issues.append(f"{name}: {key_dupes} duplicate (amfi_code, date) pairs")

    if name == "08_investor_transactions.csv":
        if "amount_inr" in df.columns and (df["amount_inr"] <= 0).any():
            issues.append(f"{name}: {(df['amount_inr'] <= 0).sum()} rows with amount <= 0")

    return issues


def explore_fund_master(master: pd.DataFrame) -> None:
    """Task 6 - unique fund houses, categories, sub-categories and risk grades."""
    print("=" * 78)
    print("FUND MASTER EXPLORATION")
    print("=" * 78)
    for col in ["fund_house", "category", "sub_category", "risk_category", "plan"]:
        if col not in master.columns:
            print(f"\n{col}: column not found in fund master")
            continue
        values = sorted(master[col].dropna().unique())
        print(f"\n{col} ({len(values)} unique):")
        for v in values:
            print(f"  - {v}")
    print(
        "\nAMFI scheme codes are numeric IDs assigned by AMFI to each scheme + plan + option"
        "\ncombination, so Regular and Direct plans of the same fund carry different codes."
    )


def validate_amfi_codes(master: pd.DataFrame, nav: pd.DataFrame) -> list[str]:
    """Task 7 - every code in fund_master must exist in nav_history (and vice versa)."""
    master_codes = set(master["amfi_code"].astype(str))
    nav_codes = set(nav["amfi_code"].astype(str))
    missing_in_nav = sorted(master_codes - nav_codes)
    orphan_in_nav = sorted(nav_codes - master_codes)

    lines = [
        f"fund_master codes: {len(master_codes)}",
        f"nav_history codes: {len(nav_codes)}",
        f"codes in fund_master but not in nav_history: {missing_in_nav or 'none'}",
        f"codes in nav_history but not in fund_master: {orphan_in_nav or 'none'}",
    ]
    per_code = nav.groupby("amfi_code").agg(rows=("nav", "size"), first=("date", "min"), last=("date", "max"))
    lines.append(
        f"NAV rows per scheme: min {per_code['rows'].min()}, max {per_code['rows'].max()}; "
        f"date range {per_code['first'].min()} to {per_code['last'].max()}"
    )
    short = per_code[per_code["rows"] < per_code["rows"].max()]
    if not short.empty:
        lines.append(f"schemes with fewer NAV rows than the longest series: {', '.join(short.index)}")
    print("\n".join(lines))
    return lines


def write_summary(frames: dict[str, pd.DataFrame], issues: list[str], code_lines: list[str]) -> Path:
    """Write the short data quality summary required by task 7."""
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    out = REPORT_DIR / "data_quality_summary.txt"
    lines = ["DATA QUALITY SUMMARY - Day 1 ingestion", "", "Datasets loaded:"]
    for name, df in frames.items():
        lines.append(f"  {name}: {df.shape[0]:,} rows x {df.shape[1]} columns")
    lines += ["", "AMFI code validation:"] + [f"  {l}" for l in code_lines]
    lines += ["", "Anomalies found:"]
    lines += [f"  - {i}" for i in issues] or ["  none"]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--download", action="store_true", help="download missing CSVs into data/raw/")
    args = parser.parse_args()

    if args.download:
        download_missing()

    frames = load_all()
    if not frames:
        print("No datasets found. Copy the 10 CSVs into data/raw/ or use --download.")
        return 1

    issues: list[str] = []
    for name, df in frames.items():
        issues += profile(name, df)

    code_lines = ["fund_master / nav_history not both loaded - validation skipped"]
    master = frames.get("01_fund_master.csv")
    nav = frames.get("02_nav_history.csv")
    if master is not None:
        explore_fund_master(master)
    if master is not None and nav is not None:
        code_lines = validate_amfi_codes(master, nav)

    out = write_summary(frames, issues, code_lines)
    print(f"\nData quality summary written to {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
