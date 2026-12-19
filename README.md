# Bluestock Mutual Fund Analytics Capstone

End-to-end data engineering and analytics project for the Indian mutual fund industry (AMFI, mfapi.in).

## Day 1: Project setup and data ingestion

### Folder structure
data/raw, data/processed, data/db, notebooks, sql, dashboard, reports, scripts

### How to run
```
pip install -r requirements.txt
python scripts/data_ingestion.py
python scripts/live_nav_fetch.py
```

### Scripts
- `scripts/data_ingestion.py`: loads all 10 CSV datasets, prints shape, dtypes and head, explores the fund master, validates AMFI codes, writes `reports/data_quality_summary.txt`
- `scripts/live_nav_fetch.py`: fetches live NAV from mfapi.in for HDFC Top 100 Direct (125497) and 5 bluechip schemes (119551, 120503, 118632, 119092, 120841) and saves raw CSVs in `data/raw/`

### Data quality summary

**Datasets loaded: 10/10**

| File | Rows | Columns |
|---|---|---|
| 01_fund_master | 40 | 15 |
| 02_nav_history | 46,000 | 3 |
| 03_aum_by_fund_house | 90 | 5 |
| 04_monthly_sip_inflows | 48 | 6 |
| 05_category_inflows | 144 | 3 |
| 06_industry_folio_count | 21 | 6 |
| 07_scheme_performance | 40 | 19 |
| 08_investor_transactions | 32,778 | 13 |
| 09_portfolio_holdings | 322 | 8 |
| 10_benchmark_indices | 8,050 | 3 |

**AMFI code validation**
- 40 codes in fund_master, 40 in nav_history
- Codes in fund_master but not in nav_history: none
- Codes in nav_history but not in fund_master: none
- Every scheme has exactly 1,150 NAV rows (2022-01-03 to 2026-05-29)

**Fund master:** 10 fund houses, 2 categories (Debt, Equity), 12 sub-categories, 5 risk grades (Low, Moderate, Moderately High, High, Very High), 2 plans (Direct, Regular).

**Anomalies found**
- `04_monthly_sip_inflows.csv`: `yoy_growth_pct` has 12 missing values. These are the 2022 months, which have no prior-year data to compare against, so they are expected.
- Date columns (`launch_date`, `date`, `transaction_date`, `portfolio_date`) load as text, not datetime. They will be converted in Day 2 cleaning.
- The provided NAV history ends on 2026-05-29, while live NAV from mfapi.in runs to 2026-12-18. The two sources cover different periods.
- The provided NAV history starts in 2022. The live data goes back to 2012-2013.
- `07_scheme_performance.csv` and `09_portfolio_holdings.csv` are synthetic, so some values look unrealistic (for example, a Power Grid weight of 13.85% in SBI Bluechip). These need a sense check before analysis.

**Live NAV fetch:** 6/6 schemes saved to `data/raw/`.
