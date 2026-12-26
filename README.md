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

## Day 2: Data cleaning and SQLite database

### How to run
Run these from the project root (the folder containing `data/`):
```
pip install tabulate
python clean_data.py
python load_db.py
python run_queries.py
python generate_data_dictionary.py
```

### Files
- `clean_data.py`: cleans the datasets and writes 10 `*_clean.csv` files to `data/processed/`, plus `cleaning_report.md` and `rejected_transactions.csv`
- `schema.sql`: SQLite star schema (`dim_fund`, `dim_date`, `fact_nav`, `fact_transactions`, `fact_performance`, `fact_aum`) with primary and foreign keys
- `load_db.py`: creates `bluestock_mf.db` with SQLAlchemy `to_sql` and verifies row counts and foreign keys (`data/processed/row_count_check.md`)
- `queries.sql`: 10 analytical queries; `run_queries.py` runs them and saves `reports/query_results.md`
- `generate_data_dictionary.py`: builds `data_dictionary.md` (all columns, types, business definitions, source files)

### Cleaning rules
- **nav_history:** dates parsed, sorted by `amfi_code` + `date`, duplicates removed, NAV must be > 0, weekends and holidays forward-filled (`is_filled = 1`)
- **investor_transactions:** type standardised to SIP / Lumpsum / Redemption, amount > 0, dates normalised, KYC checked against Verified / Pending / Rejected (anything else becomes Unknown); invalid rows go to `rejected_transactions.csv`
- **scheme_performance:** values coerced to numeric, expense ratio checked against 0.1% to 2.5%, anomalies flagged in `anomaly_flag` and `anomaly_reason`

### Cleaning results
- nav_history: 46,000 source rows, <cleaned rows> after forward-fill
- investor_transactions: 32,778 source rows, <cleaned rows>, <rejected rows> rejected
- scheme_performance: <n> rows flagged as anomalies (for example, liquid funds have Sharpe ratios equal to their 3-year return)
- Row counts: cleaned CSVs match the database tables, with 0 foreign key violations

### Database
Star schema in `bluestock_mf.db`. Supporting tables (`monthly_sip_inflows`, `category_inflows`, `industry_folio_count`, `portfolio_holdings`, `benchmark_indices`) are loaded as-is. See `data_dictionary.md` for every column.

## Day 3: Mutual fund performance analytics

### How to run
Run from the project root (the folder containing `data/`):

```cmd
python -m pip install -r requirements.txt
jupyter notebook notebooks\Performance_Analytics.ipynb
```

Open the notebook and choose **Kernel → Restart & Run All**. The notebook locates the project root relative to its own working directory, reads the cleaned NAV, fund master and benchmark files from `data/processed/`, and writes its outputs to the project root.

### Analysis
- Computes daily NAV returns for all 40 schemes and prints distribution and extreme-move checks.
- Compares 1-year, 3-year and 5-year CAGR. The available NAV history runs from 2022-01-03 to 2026-05-29, so 5-year CAGR is unavailable and is left blank.
- Calculates annualized Sharpe and Sortino ratios using a 6.5% annual risk-free rate and 252 trading days.
- Regresses each fund's daily returns on NIFTY100 returns to estimate annualized alpha and beta.
- Calculates maximum drawdown and its peak-to-trough dates.
- Ranks funds with a 0–100 weighted score: 30% 3-year CAGR, 25% Sharpe, 20% alpha, 15% inverse expense ratio and 10% inverse drawdown severity.
- Plots the five highest-scoring funds against NIFTY50 and NIFTY100 over the available three-year window and calculates annualized tracking error.

### Outputs
- `fund_scorecard.csv`: all 40 schemes, score inputs, component ranks and overall rank.
- `alpha_beta.csv`: alpha, beta, regression statistics, CAGR and drawdown fields for all schemes.
- `cagr_comparison.csv`: CAGR values and period start dates for all schemes.
- `tracking_error_top5.csv`: annualized tracking error against NIFTY50 and NIFTY100 for the top five funds.
- `benchmark_comparison.png`: indexed growth comparison chart.
- `notebooks/Performance_Analytics.ipynb`: executed analysis and reproducible workflow.

## Day 4: Exploratory data analysis

### How to run
From the project root:

```cmd
jupyter notebook notebooks\EDA_Analysis.ipynb
```

Choose **Kernel → Restart & Run All**. The notebook reads the cleaned CSVs from `data/processed/` and exports 18 report-ready PNG charts to `reports/eda_charts/`; interactive Plotly charts display in Jupyter.

### Analysis and coverage
The notebook includes all 40 daily NAV histories, fund-house AUM snapshots by year, monthly SIP inflows, category inflows, investor demographics and geography, folio growth, a 10-fund daily return correlation matrix, and equal-weighted equity-fund sector allocation. Ten data-backed EDA findings appear in Markdown with chart references.

The source windows vary by dataset: NAV ends 2026-05-29; AUM has nine reporting dates; investor transactions run through 2025-05-30; category inflows cover 12 months; folio observations are quarterly; and portfolio holdings are a 2025-12-31 snapshot. The notebook labels these coverage limits in its introduction.


## Day 5: Advanced risk and investor analytics

### How to run
From the project root:

```cmd
jupyter notebook notebooks\Advanced_Analytics.ipynb
python recommender.py --risk-appetite Moderate
```

Omit `--risk-appetite` to enter `Low`, `Moderate`, or `High` at the prompt. The recommender uses historical daily Sharpe with a 6.5% annual risk-free rate and 252 trading days. Its risk bands are Low → Low; Moderate → Moderate and Moderately High; High → High and Very High.

### Analysis and outputs
- `var_cvar_report.csv`: signed 5th-percentile daily return and mean return below that threshold for all 40 schemes.
- `reports/rolling_sharpe_chart.png`: rolling 90-day mean / standard deviation × √252 for five funds with the highest full-history Sharpe.
- `investor_cohort_report.csv`: first-transaction-year SIP averages, gross SIP plus lumpsum contributions, and most frequent SIP fund.
- `sip_continuity_report.csv`: investors with at least six SIP transactions, average gap, and the >35-day at-risk flag.
- `sector_hhi_report.csv`: sector HHI for equity schemes represented in the 2025-12-31 holdings snapshot.
- `reports/sector_hhi_concentration.png`: visual comparison of sector HHI across represented equity funds.

Investor and SIP continuity results use the available transaction window, 2024-01-01 through 2025-05-30. Rolling Sharpe follows the requested formula without risk-free subtraction; historical VaR and CVaR are reported as signed returns, so more negative values indicate worse downside tails.

## Capstone task tracker

- [x] Advanced analytics task: calculate VaR/CVaR and rolling Sharpe, analyze investor cohorts and SIP continuity, build the risk-appetite recommender, and compare sector HHI.
