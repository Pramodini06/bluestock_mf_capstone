"""Day 2 - Task 1-3: clean the datasets and write 10 cleaned CSVs to data/processed/."""
from pathlib import Path

import numpy as np
import pandas as pd

RAW_DIR = Path("data/raw")
PROC_DIR = Path("data/processed")
PROC_DIR.mkdir(parents=True, exist_ok=True)

PREFIXES = {
    "01": "fund_master", "02": "nav_history", "03": "aum_by_fund_house",
    "04": "monthly_sip_inflows", "05": "category_inflows",
    "06": "industry_folio_count", "07": "scheme_performance",
    "08": "investor_transactions", "09": "portfolio_holdings",
    "10": "benchmark_indices",
}
LOG: list[str] = []


def log(msg: str) -> None:
    print(msg)
    LOG.append(msg)


def read_raw(prefix: str) -> pd.DataFrame:
    matches = sorted(RAW_DIR.glob(f"{prefix}_*.csv"))
    if not matches:
        raise FileNotFoundError(f"{prefix}_*.csv not found in {RAW_DIR}")
    return pd.read_csv(matches[0])


def strip_strings(df: pd.DataFrame) -> pd.DataFrame:
    for col in df.select_dtypes(include=["object", "string"]).columns:
        df[col] = df[col].astype("string").str.strip()
    return df


def parse_dates(s: pd.Series) -> pd.Series:
    """ISO first, then fall back to day-first mixed formats (e.g. 25/12/2024)."""
    out = pd.to_datetime(s, errors="coerce", format="%Y-%m-%d")
    bad = out.isna() & s.notna()
    if bad.any():
        out[bad] = pd.to_datetime(s[bad], errors="coerce", dayfirst=True, format="mixed")
    return out


# ---------------------------------------------------------------- fund master
def clean_fund_master(fm: pd.DataFrame) -> pd.DataFrame:
    df = strip_strings(fm.copy())
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce").astype("Int64")
    n_dup = int(df.duplicated("amfi_code").sum())
    df = df.dropna(subset=["amfi_code"]).drop_duplicates("amfi_code", keep="last")
    df["launch_date"] = parse_dates(df["launch_date"])
    for col in ["expense_ratio_pct", "exit_load_pct", "min_sip_amount", "min_lumpsum_amount"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    bad_er = ~df["expense_ratio_pct"].between(0.1, 2.5)
    log(f"fund_master: {len(fm)} -> {len(df)} rows; duplicate codes removed: {n_dup}; "
        f"expense ratio outside 0.1-2.5%: {int(bad_er.sum())}")
    return df.reset_index(drop=True)


# ----------------------------------------------------------------- nav history
def clean_nav(nav: pd.DataFrame, valid_codes: set) -> pd.DataFrame:
    df = nav.copy()
    n_src = len(df)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce")
    df["date"] = parse_dates(df["date"].astype("string").str.strip())
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna(subset=["amfi_code", "date"])
    df["amfi_code"] = df["amfi_code"].astype(int)

    df = df.sort_values(["amfi_code", "date"])
    n_dup = int(df.duplicated(["amfi_code", "date"]).sum())
    df = df.drop_duplicates(["amfi_code", "date"], keep="last")

    invalid = df["nav"].isna() | (df["nav"] <= 0)
    n_invalid = int(invalid.sum())
    df.loc[invalid, "nav"] = np.nan          # will be forward-filled below

    orphan = ~df["amfi_code"].isin(valid_codes)
    n_orphan = int(orphan.sum())
    df = df[~orphan]

    parts = []
    for code, g in df.groupby("amfi_code"):
        g = g.set_index("date")[["nav"]]
        g = g.reindex(pd.date_range(g.index.min(), g.index.max(), freq="D"))
        g["is_filled"] = g["nav"].isna().astype(int)
        g["nav"] = g["nav"].ffill()
        g = g.dropna(subset=["nav"])
        g.insert(0, "amfi_code", code)
        g.index.name = "date"
        parts.append(g.reset_index())
    out = pd.concat(parts, ignore_index=True)
    assert (out["nav"] > 0).all()
    log(f"nav_history: {n_src} source rows; duplicates removed: {n_dup}; invalid NAV (<=0/NaN) "
        f"replaced: {n_invalid}; orphan codes removed: {n_orphan}; "
        f"forward-filled calendar days added: {int(out['is_filled'].sum())}; final rows: {len(out)}")
    return out


# ------------------------------------------------------- investor transactions
TYPE_MAP = {
    "sip": "SIP", "systematicinvestmentplan": "SIP",
    "lumpsum": "Lumpsum", "lump": "Lumpsum", "onetime": "Lumpsum", "purchase": "Lumpsum",
    "redemption": "Redemption", "redeem": "Redemption", "withdrawal": "Redemption",
    "sell": "Redemption",
}
VALID_KYC = {"Verified", "Pending", "Rejected"}


def clean_transactions(tx: pd.DataFrame, valid_codes: set) -> pd.DataFrame:
    df = strip_strings(tx.copy())
    n_src = len(df)
    df["transaction_date"] = parse_dates(df["transaction_date"].astype("string"))

    key = (df["transaction_type"].astype("string").str.lower()
           .str.replace(r"[^a-z]", "", regex=True))
    df["transaction_type"] = key.map(TYPE_MAP)

    amt = df["amount_inr"].astype("string").str.replace(r"[^0-9.\-]", "", regex=True)
    df["amount_inr"] = pd.to_numeric(amt, errors="coerce")

    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce")
    df["kyc_status"] = df["kyc_status"].astype("string").str.title()
    bad_kyc = ~df["kyc_status"].isin(VALID_KYC)
    n_bad_kyc = int(bad_kyc.sum())
    df.loc[bad_kyc, "kyc_status"] = "Unknown"

    for col, fn in [("gender", str.title), ("city_tier", str.upper)]:
        df[col] = df[col].astype("string").map(lambda v: fn(v) if isinstance(v, str) else v)
    df["annual_income_lakh"] = pd.to_numeric(df["annual_income_lakh"], errors="coerce")

    reasons = pd.Series("", index=df.index)
    reasons[df["transaction_date"].isna()] += "bad_date;"
    reasons[df["transaction_type"].isna()] += "bad_type;"
    reasons[df["amount_inr"].isna() | (df["amount_inr"] <= 0)] += "bad_amount;"
    reasons[~df["amfi_code"].isin(valid_codes)] += "unknown_amfi_code;"
    rejected = df[reasons != ""].assign(reject_reason=reasons[reasons != ""])
    df = df[reasons == ""].copy()

    n_dup = int(df.duplicated().sum())
    df = df.drop_duplicates()
    df["amfi_code"] = df["amfi_code"].astype(int)
    df = df.sort_values(["transaction_date", "investor_id"]).reset_index(drop=True)
    df.insert(0, "txn_id", np.arange(1, len(df) + 1))

    rejected.to_csv(PROC_DIR / "rejected_transactions.csv", index=False)
    log(f"investor_transactions: {n_src} source rows; rejected: {len(rejected)}; "
        f"exact duplicates removed: {n_dup}; invalid KYC values set to 'Unknown': {n_bad_kyc}; "
        f"final rows: {len(df)}")
    log("  transaction_type counts: " + str(df["transaction_type"].value_counts().to_dict()))
    log("  kyc_status counts: " + str(df["kyc_status"].value_counts().to_dict()))
    return df


# ---------------------------------------------------------- scheme performance
RETURN_COLS = ["return_1yr_pct", "return_3yr_pct", "return_5yr_pct", "benchmark_3yr_pct"]
METRIC_COLS = RETURN_COLS + ["alpha", "beta", "sharpe_ratio", "sortino_ratio",
                             "std_dev_ann_pct", "max_drawdown_pct", "aum_crore",
                             "expense_ratio_pct", "morningstar_rating"]


def clean_performance(sp: pd.DataFrame, valid_codes: set) -> pd.DataFrame:
    df = strip_strings(sp.copy())
    n_src = len(df)
    df["amfi_code"] = pd.to_numeric(df["amfi_code"], errors="coerce")
    before_nulls = df[METRIC_COLS].isna().sum().sum()
    for col in METRIC_COLS:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    coerced = int(df[METRIC_COLS].isna().sum().sum() - before_nulls)
    df = df.dropna(subset=["amfi_code"]).drop_duplicates("amfi_code", keep="last")
    df["amfi_code"] = df["amfi_code"].astype(int)
    df = df[df["amfi_code"].isin(valid_codes)]

    reasons = pd.Series("", index=df.index)

    def flag(mask, text):
        reasons[mask] += text + ";"

    flag(df[METRIC_COLS].isna().any(axis=1), "missing_metric")
    flag(~df["expense_ratio_pct"].between(0.1, 2.5), "expense_ratio_out_of_0.1-2.5")
    for col in RETURN_COLS:
        flag((df[col] < -100) | (df[col] > 150), f"{col}_implausible")
    flag(df["sharpe_ratio"].abs() > 3, "sharpe_implausible_(>3)")
    flag(df["sortino_ratio"].abs() > 6, "sortino_implausible_(>6)")
    flag(df["std_dev_ann_pct"] <= 0, "std_dev_not_positive")
    flag(df["beta"] < 0, "negative_beta")
    flag(df["max_drawdown_pct"] > 0, "drawdown_positive")
    flag(df["aum_crore"] <= 0, "aum_not_positive")
    flag(~df["morningstar_rating"].between(1, 5), "rating_out_of_1-5")

    df["anomaly_flag"] = (reasons != "").astype(int)
    df["anomaly_reason"] = reasons.str.rstrip(";").replace("", pd.NA)
    log(f"scheme_performance: {n_src} -> {len(df)} rows; non-numeric values coerced to NaN: "
        f"{coerced}; flagged anomalies: {int(df['anomaly_flag'].sum())}")
    if df["anomaly_flag"].sum():
        for _, r in df[df["anomaly_flag"] == 1].iterrows():
            log(f"  - {r['amfi_code']} {r['scheme_name']}: {r['anomaly_reason']}")
    return df.reset_index(drop=True)


# ---------------------------------------------------------------- everything else
def clean_generic(name: str, df: pd.DataFrame) -> pd.DataFrame:
    out = strip_strings(df.copy())
    n_src = len(out)
    for col in out.columns:
        if "date" in col.lower() or col.lower() in {"month", "period"}:
            parsed = parse_dates(out[col].astype("string"))
            if parsed.notna().mean() > 0.9:      # only convert genuine date columns
                out[col] = parsed
    out = out.drop_duplicates().reset_index(drop=True)
    log(f"{name}: {n_src} -> {len(out)} rows; exact duplicates removed: {n_src - len(out)}; "
        f"null cells: {int(out.isna().sum().sum())}")
    return out


def main() -> None:
    raw = {name: read_raw(p) for p, name in PREFIXES.items()}

    fm = clean_fund_master(raw["fund_master"])
    codes = set(fm["amfi_code"].astype(int))
    cleaned = {
        "fund_master": fm,
        "nav_history": clean_nav(raw["nav_history"], codes),
        "investor_transactions": clean_transactions(raw["investor_transactions"], codes),
        "scheme_performance": clean_performance(raw["scheme_performance"], codes),
    }
    aum = clean_generic("aum_by_fund_house", raw["aum_by_fund_house"])
    mismatch = int((abs(aum["aum_lakh_crore"] * 100000 - aum["aum_crore"]) > 1).sum())
    log(f"aum_by_fund_house: rows where aum_crore != aum_lakh_crore x 1,00,000: {mismatch}")
    cleaned["aum_by_fund_house"] = aum
    for name in ["monthly_sip_inflows", "category_inflows", "industry_folio_count",
                 "portfolio_holdings", "benchmark_indices"]:
        cleaned[name] = clean_generic(name, raw[name])

    for name, df in cleaned.items():
        df.to_csv(PROC_DIR / f"{name}_clean.csv", index=False, date_format="%Y-%m-%d")
    (PROC_DIR / "cleaning_report.md").write_text(
        "# Cleaning report\n\n" + "\n".join(f"- {m}" if not m.startswith("  ") else m
                                          for m in LOG), encoding="utf-8")
    log(f"\nWrote {len(cleaned)} cleaned CSVs to {PROC_DIR}/")


if __name__ == "__main__":
    main()
