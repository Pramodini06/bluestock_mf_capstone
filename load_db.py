"""Day 2 - Task 4-5: create the SQLite star schema and load cleaned data with SQLAlchemy."""
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, event, text

PROC_DIR = Path("data/processed")
RAW_DIR = Path("data/raw")
DB_PATH = Path("bluestock_mf.db")
SCHEMA = Path("schema.sql")

EXTRA_TABLES = ["monthly_sip_inflows", "category_inflows", "industry_folio_count",
                "portfolio_holdings", "benchmark_indices"]
RAW_PREFIX = {"fund_master": "01", "nav_history": "02", "aum_by_fund_house": "03",
              "monthly_sip_inflows": "04", "category_inflows": "05",
              "industry_folio_count": "06", "scheme_performance": "07",
              "investor_transactions": "08", "portfolio_holdings": "09",
              "benchmark_indices": "10"}


def read_clean(name: str) -> pd.DataFrame:
    return pd.read_csv(PROC_DIR / f"{name}_clean.csv")


def date_key(s: pd.Series) -> pd.Series:
    return pd.to_datetime(s).dt.strftime("%Y%m%d").astype(int)


def build_dim_date(dates: pd.Series) -> pd.DataFrame:
    d = pd.DataFrame({"full_date": pd.to_datetime(dates.dropna().unique())}).sort_values("full_date")
    d["date_key"] = d["full_date"].dt.strftime("%Y%m%d").astype(int)
    d["year"] = d["full_date"].dt.year
    d["quarter"] = d["full_date"].dt.quarter
    d["month"] = d["full_date"].dt.month
    d["month_name"] = d["full_date"].dt.month_name()
    d["day"] = d["full_date"].dt.day
    d["day_of_week"] = d["full_date"].dt.dayofweek
    d["day_name"] = d["full_date"].dt.day_name()
    d["is_weekend"] = (d["day_of_week"] >= 5).astype(int)
    fy_start = d["year"].where(d["month"] >= 4, d["year"] - 1)
    d["fiscal_year"] = "FY" + fy_start.astype(str) + "-" + ((fy_start + 1) % 100).astype(str).str.zfill(2)
    d["full_date"] = d["full_date"].dt.strftime("%Y-%m-%d")
    return d[["date_key", "full_date", "year", "quarter", "month", "month_name", "day",
              "day_of_week", "day_name", "is_weekend", "fiscal_year"]]


def stringify_dates(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    for col in df.columns:
        if "date" in col.lower() and df[col].dtype == object:
            parsed = pd.to_datetime(df[col], errors="coerce")
            if parsed.notna().mean() > 0.9:
                df[col] = parsed.dt.strftime("%Y-%m-%d")
    return df


def main() -> None:
    if DB_PATH.exists():
        DB_PATH.unlink()
    engine = create_engine(f"sqlite:///{DB_PATH}")

    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys=ON")

    raw_conn = engine.raw_connection()
    raw_conn.executescript(SCHEMA.read_text(encoding="utf-8"))
    raw_conn.commit()
    raw_conn.close()

    fm = stringify_dates(read_clean("fund_master"))
    nav = read_clean("nav_history")
    tx = read_clean("investor_transactions")
    perf = read_clean("scheme_performance")
    aum = read_clean("aum_by_fund_house")

    all_dates = pd.concat([nav["date"], tx["transaction_date"], aum["date"]])
    dim_date = build_dim_date(all_dates)

    nav["date_key"] = date_key(nav["date"])
    tx["date_key"] = date_key(tx["transaction_date"])
    aum["date_key"] = date_key(aum["date"])

    tables = {
        "dim_fund": fm,
        "dim_date": dim_date,
        "fact_nav": nav[["amfi_code", "date_key", "nav", "is_filled"]],
        "fact_transactions": tx[["txn_id", "investor_id", "date_key", "amfi_code",
                                 "transaction_type", "amount_inr", "state", "city",
                                 "city_tier", "age_group", "gender", "annual_income_lakh",
                                 "payment_mode", "kyc_status"]],
        "fact_performance": perf[["amfi_code", "return_1yr_pct", "return_3yr_pct",
                                  "return_5yr_pct", "benchmark_3yr_pct", "alpha", "beta",
                                  "sharpe_ratio", "sortino_ratio", "std_dev_ann_pct",
                                  "max_drawdown_pct", "aum_crore", "expense_ratio_pct",
                                  "morningstar_rating", "risk_grade", "anomaly_flag",
                                  "anomaly_reason"]],
        "fact_aum": aum[["date_key", "fund_house", "aum_lakh_crore", "aum_crore", "num_schemes"]],
    }
    for name, df in tables.items():                       # parents first, children after
        df.to_sql(name, engine, if_exists="append", index=False, chunksize=5000)
        print(f"loaded {name}: {len(df)} rows")

    for name in EXTRA_TABLES:                             # supporting datasets
        df = stringify_dates(read_clean(name))
        df.to_sql(name, engine, if_exists="replace", index=False)
        print(f"loaded {name}: {len(df)} rows")

    verify(engine)


def verify(engine) -> None:
    table_for = {"fund_master": "dim_fund", "nav_history": "fact_nav",
                 "aum_by_fund_house": "fact_aum", "scheme_performance": "fact_performance",
                 "investor_transactions": "fact_transactions",
                 **{n: n for n in EXTRA_TABLES}}
    lines = ["# Row count verification", "",
             "| Dataset | Source CSV | Cleaned CSV | SQLite table | DB rows | Match |",
             "|---|---|---|---|---|---|"]
    ok = True
    with engine.connect() as conn:
        for name, table in table_for.items():
            src_file = sorted(RAW_DIR.glob(f"{RAW_PREFIX[name]}_*.csv"))
            src = len(pd.read_csv(src_file[0])) if src_file else "n/a"
            clean = len(read_clean(name))
            db = conn.execute(text(f"SELECT COUNT(*) FROM {table}")).scalar()
            match = "yes" if clean == db else "NO"
            ok &= clean == db
            lines.append(f"| {name} | {src} | {clean} | {table} | {db} | {match} |")
        fk_issues = conn.execute(text("PRAGMA foreign_key_check")).fetchall()
    lines += ["", "Cleaned vs DB must match. Source vs cleaned can differ: nav_history gains "
              "forward-filled weekend/holiday rows; duplicates/invalid rows are removed.",
              f"Foreign key violations: {len(fk_issues)}"]
    Path("data/processed/row_count_check.md").write_text("\n".join(lines), encoding="utf-8")
    print("\n" + "\n".join(lines))
    print("\nALL ROW COUNTS MATCH" if ok and not fk_issues else "\nCHECK MISMATCHES ABOVE")


if __name__ == "__main__":
    main()
