from pathlib import Path
import argparse
import numpy as np
import pandas as pd

RISK_BANDS = {
    "Low": ["Low"],
    "Moderate": ["Moderate", "Moderately High"],
    "High": ["High", "Very High"],
}
RISK_FREE_ANNUAL = 0.065
TRADING_DAYS = 252

def recommend_funds(risk_appetite: str, project_root: Path | None = None) -> pd.DataFrame:
    key = risk_appetite.strip().title()
    if key not in RISK_BANDS:
        raise ValueError("risk_appetite must be Low, Moderate, or High")
    root = project_root or Path(__file__).resolve().parent
    data = root / "data" / "processed"
    nav = pd.read_csv(data / "nav_history_clean.csv", parse_dates=["date"]).sort_values(["amfi_code", "date"])
    funds = pd.read_csv(data / "fund_master_clean.csv")
    nav["daily_return"] = nav.groupby("amfi_code")["nav"].pct_change()
    stats = nav.dropna(subset=["daily_return"]).groupby("amfi_code")["daily_return"].agg(["mean", "std"])
    stats["sharpe_ratio"] = (stats["mean"] - RISK_FREE_ANNUAL / TRADING_DAYS) / stats["std"] * np.sqrt(TRADING_DAYS)
    ranked = stats.reset_index().merge(funds[["amfi_code", "scheme_name", "risk_category", "expense_ratio_pct"]], on="amfi_code")
    eligible = ranked[ranked["risk_category"].isin(RISK_BANDS[key])].sort_values("sharpe_ratio", ascending=False)
    return eligible.head(3)[["scheme_name", "risk_category", "sharpe_ratio", "expense_ratio_pct"]].reset_index(drop=True)

def main() -> None:
    parser = argparse.ArgumentParser(description="Recommend up to three funds by risk appetite and historical Sharpe ratio.")
    parser.add_argument("--risk-appetite", choices=["Low", "Moderate", "High"], help="Risk appetite; prompted if omitted")
    args = parser.parse_args()
    appetite = args.risk_appetite or input("Risk appetite (Low / Moderate / High): ").strip().title()
    try:
        result = recommend_funds(appetite)
    except ValueError as exc:
        parser.error(str(exc))
    if result.empty:
        print("No matching funds found.")
    else:
        print(f"\nTop funds for {appetite} risk appetite (full-history Sharpe, 6.5% annual Rf):")
        print(result.to_string(index=False, formatters={"sharpe_ratio": "{:.3f}".format, "expense_ratio_pct": "{:.2f}%".format}))

if __name__ == "__main__":
    main()
