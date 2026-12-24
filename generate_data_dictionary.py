"""Build data_dictionary.md from the cleaned CSVs (types are read from the data itself)."""
from pathlib import Path

import pandas as pd

PROC = Path("data/processed")
RAW = Path("data/raw")

SOURCES = {
    "fund_master": ("01", "dim_fund", "Master list of schemes with category, plan, benchmark, costs, manager and risk."),
    "nav_history": ("02", "fact_nav", "Daily NAV per scheme. Cleaned: sorted, de-duplicated, NAV > 0, weekends/holidays forward-filled."),
    "aum_by_fund_house": ("03", "fact_aum", "Periodic AUM snapshot per fund house (industry-level, not per scheme)."),
    "monthly_sip_inflows": ("04", "monthly_sip_inflows", "Industry monthly SIP inflow series."),
    "category_inflows": ("05", "category_inflows", "Industry inflows by fund category."),
    "industry_folio_count": ("06", "industry_folio_count", "Industry folio (investor account) counts."),
    "scheme_performance": ("07", "fact_performance", "Point-in-time returns, risk ratios, AUM and expense ratio per scheme. Cleaned with anomaly flags."),
    "investor_transactions": ("08", "fact_transactions", "Individual investor transactions (SIP / Lumpsum / Redemption) with demographics."),
    "portfolio_holdings": ("09", "portfolio_holdings", "Scheme portfolio holdings."),
    "benchmark_indices": ("10", "benchmark_indices", "Benchmark index values used to compare fund performance."),
}

DEFS = {
    "amfi_code": "Unique AMFI scheme code. Regular and Direct plans of one fund have different codes.",
    "fund_house": "Asset management company (AMC) that manages the scheme.",
    "scheme_name": "Official scheme name including plan and option.",
    "category": "Broad asset class / SEBI category (Equity or Debt) or fund category.",
    "sub_category": "SEBI sub-category, e.g. Large Cap, Mid Cap, Liquid, Gilt.",
    "plan": "Regular (distributor commission, higher cost) or Direct (no commission, lower cost).",
    "launch_date": "Scheme launch date.",
    "benchmark": "Benchmark index the scheme is measured against.",
    "expense_ratio_pct": "Annual fee charged by the fund as a % of assets (total expense ratio).",
    "exit_load_pct": "Penalty (% of redemption value) for exiting early.",
    "min_sip_amount": "Minimum SIP instalment in INR.",
    "min_lumpsum_amount": "Minimum one-time investment in INR.",
    "fund_manager": "Lead fund manager.",
    "risk_category": "Riskometer category of the scheme.",
    "sebi_category_code": "Internal code for the SEBI category (EC = equity, DC = debt, EI = index/ETF).",
    "date": "Observation / snapshot date.",
    "nav": "Net Asset Value per unit in INR on that date.",
    "is_filled": "1 if the NAV was forward-filled for a weekend/holiday/invalid day, else 0.",
    "aum_lakh_crore": "Assets under management in INR lakh crore.",
    "aum_crore": "Assets under management in INR crore.",
    "num_schemes": "Number of schemes run by the fund house.",
    "return_1yr_pct": "Trailing 1-year return (%).",
    "return_3yr_pct": "Trailing 3-year annualised return (%).",
    "return_5yr_pct": "Trailing 5-year annualised return (%).",
    "benchmark_3yr_pct": "Benchmark's 3-year annualised return (%).",
    "alpha": "Excess return versus the benchmark after adjusting for risk.",
    "beta": "Sensitivity to market moves (1 = moves with the market).",
    "sharpe_ratio": "Return per unit of total risk (higher is better).",
    "sortino_ratio": "Return per unit of downside risk (higher is better).",
    "std_dev_ann_pct": "Annualised standard deviation of returns (volatility, %).",
    "max_drawdown_pct": "Largest peak-to-trough fall (%, negative).",
    "morningstar_rating": "Morningstar star rating, 1 to 5.",
    "risk_grade": "Risk grade label (Low ... Very High).",
    "anomaly_flag": "1 if any automated validation rule failed for the row.",
    "anomaly_reason": "Semicolon-separated list of failed validation rules.",
    "txn_id": "Surrogate transaction ID generated during cleaning.",
    "investor_id": "Pseudonymous investor identifier.",
    "transaction_date": "Date the transaction occurred.",
    "transaction_type": "SIP, Lumpsum or Redemption (standardised).",
    "amount_inr": "Transaction value in INR (> 0).",
    "state": "Investor's state.",
    "city": "Investor's city.",
    "city_tier": "T30 = top 30 cities, B30 = beyond top 30 (SEBI classification).",
    "age_group": "Investor age bucket.",
    "gender": "Investor gender.",
    "annual_income_lakh": "Investor annual income in INR lakh.",
    "payment_mode": "UPI, Net Banking, Mandate or Cheque.",
    "kyc_status": "Verified, Pending, Rejected, or Unknown (invalid source value).",
    "date_key": "Surrogate date key in YYYYMMDD format (links to dim_date).",
}


def main() -> None:
    lines = ["# Data Dictionary", "",
             "Generated from the cleaned CSVs in `data/processed/`. Database: `bluestock_mf.db` "
             "(schema in `schema.sql`).", "",
             "| Source file | Cleaned CSV | SQLite table | Description |", "|---|---|---|---|"]
    for name, (prefix, table, desc) in SOURCES.items():
        src = next(iter(sorted(RAW.glob(f"{prefix}_*.csv"))), None)
        lines.append(f"| {src.name if src else prefix + '_*.csv'} | {name}_clean.csv | {table} | {desc} |")
    for name, (prefix, table, desc) in SOURCES.items():
        path = PROC / f"{name}_clean.csv"
        if not path.exists():
            continue
        df = pd.read_csv(path)
        src = next(iter(sorted(RAW.glob(f"{prefix}_*.csv"))), None)
        lines += ["", f"## {table}", "", desc, "",
                  f"- Source: `{src.name if src else prefix + '_*.csv'}`  |  Rows: {len(df):,}", "",
                  "| Column | Data type | Nulls | Business definition |", "|---|---|---|---|"]
        for col in df.columns:
            dtype = {"int64": "INTEGER", "float64": "REAL"}.get(str(df[col].dtype), "TEXT")
            definition = DEFS.get(col, "See source data (add business definition).")
            lines.append(f"| {col} | {dtype} | {int(df[col].isna().sum())} | {definition} |")
    Path("data_dictionary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("Wrote data_dictionary.md")


if __name__ == "__main__":
    main()
