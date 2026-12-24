# Data Dictionary

Generated from the cleaned CSVs in `data/processed/`. Database: `bluestock_mf.db` (schema in `schema.sql`).

| Source file | Cleaned CSV | SQLite table | Description |
|---|---|---|---|
| 01_fund_master.csv | fund_master_clean.csv | dim_fund | Master list of schemes with category, plan, benchmark, costs, manager and risk. |
| 02_nav_history.csv | nav_history_clean.csv | fact_nav | Daily NAV per scheme. Cleaned: sorted, de-duplicated, NAV > 0, weekends/holidays forward-filled. |
| 03_aum_by_fund_house.csv | aum_by_fund_house_clean.csv | fact_aum | Periodic AUM snapshot per fund house (industry-level, not per scheme). |
| 04_monthly_sip_inflows.csv | monthly_sip_inflows_clean.csv | monthly_sip_inflows | Industry monthly SIP inflow series. |
| 05_category_inflows.csv | category_inflows_clean.csv | category_inflows | Industry inflows by fund category. |
| 06_industry_folio_count.csv | industry_folio_count_clean.csv | industry_folio_count | Industry folio (investor account) counts. |
| 07_scheme_performance.csv | scheme_performance_clean.csv | fact_performance | Point-in-time returns, risk ratios, AUM and expense ratio per scheme. Cleaned with anomaly flags. |
| 08_investor_transactions.csv | investor_transactions_clean.csv | fact_transactions | Individual investor transactions (SIP / Lumpsum / Redemption) with demographics. |
| 09_portfolio_holdings.csv | portfolio_holdings_clean.csv | portfolio_holdings | Scheme portfolio holdings. |
| 10_benchmark_indices.csv | benchmark_indices_clean.csv | benchmark_indices | Benchmark index values used to compare fund performance. |

## dim_fund

Master list of schemes with category, plan, benchmark, costs, manager and risk.

- Source: `01_fund_master.csv`  |  Rows: 40

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| amfi_code | INTEGER | 0 | Unique AMFI scheme code. Regular and Direct plans of one fund have different codes. |
| fund_house | TEXT | 0 | Asset management company (AMC) that manages the scheme. |
| scheme_name | TEXT | 0 | Official scheme name including plan and option. |
| category | TEXT | 0 | Broad asset class / SEBI category (Equity or Debt) or fund category. |
| sub_category | TEXT | 0 | SEBI sub-category, e.g. Large Cap, Mid Cap, Liquid, Gilt. |
| plan | TEXT | 0 | Regular (distributor commission, higher cost) or Direct (no commission, lower cost). |
| launch_date | TEXT | 0 | Scheme launch date. |
| benchmark | TEXT | 0 | Benchmark index the scheme is measured against. |
| expense_ratio_pct | REAL | 0 | Annual fee charged by the fund as a % of assets (total expense ratio). |
| exit_load_pct | REAL | 0 | Penalty (% of redemption value) for exiting early. |
| min_sip_amount | INTEGER | 0 | Minimum SIP instalment in INR. |
| min_lumpsum_amount | INTEGER | 0 | Minimum one-time investment in INR. |
| fund_manager | TEXT | 0 | Lead fund manager. |
| risk_category | TEXT | 0 | Riskometer category of the scheme. |
| sebi_category_code | TEXT | 0 | Internal code for the SEBI category (EC = equity, DC = debt, EI = index/ETF). |

## fact_nav

Daily NAV per scheme. Cleaned: sorted, de-duplicated, NAV > 0, weekends/holidays forward-filled.

- Source: `02_nav_history.csv`  |  Rows: 64,320

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| date | TEXT | 0 | Observation / snapshot date. |
| amfi_code | INTEGER | 0 | Unique AMFI scheme code. Regular and Direct plans of one fund have different codes. |
| nav | REAL | 0 | Net Asset Value per unit in INR on that date. |
| is_filled | INTEGER | 0 | 1 if the NAV was forward-filled for a weekend/holiday/invalid day, else 0. |

## fact_aum

Periodic AUM snapshot per fund house (industry-level, not per scheme).

- Source: `03_aum_by_fund_house.csv`  |  Rows: 90

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| date | TEXT | 0 | Observation / snapshot date. |
| fund_house | TEXT | 0 | Asset management company (AMC) that manages the scheme. |
| aum_lakh_crore | REAL | 0 | Assets under management in INR lakh crore. |
| aum_crore | INTEGER | 0 | Assets under management in INR crore. |
| num_schemes | INTEGER | 0 | Number of schemes run by the fund house. |

## monthly_sip_inflows

Industry monthly SIP inflow series.

- Source: `04_monthly_sip_inflows.csv`  |  Rows: 48

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| month | TEXT | 0 | See source data (add business definition). |
| sip_inflow_crore | INTEGER | 0 | See source data (add business definition). |
| active_sip_accounts_crore | REAL | 0 | See source data (add business definition). |
| new_sip_accounts_lakh | REAL | 0 | See source data (add business definition). |
| sip_aum_lakh_crore | REAL | 0 | See source data (add business definition). |
| yoy_growth_pct | REAL | 12 | See source data (add business definition). |

## category_inflows

Industry inflows by fund category.

- Source: `05_category_inflows.csv`  |  Rows: 144

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| month | TEXT | 0 | See source data (add business definition). |
| category | TEXT | 0 | Broad asset class / SEBI category (Equity or Debt) or fund category. |
| net_inflow_crore | REAL | 0 | See source data (add business definition). |

## industry_folio_count

Industry folio (investor account) counts.

- Source: `06_industry_folio_count.csv`  |  Rows: 21

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| month | TEXT | 0 | See source data (add business definition). |
| total_folios_crore | REAL | 0 | See source data (add business definition). |
| equity_folios_crore | REAL | 0 | See source data (add business definition). |
| debt_folios_crore | REAL | 0 | See source data (add business definition). |
| hybrid_folios_crore | REAL | 0 | See source data (add business definition). |
| others_folios_crore | REAL | 0 | See source data (add business definition). |

## fact_performance

Point-in-time returns, risk ratios, AUM and expense ratio per scheme. Cleaned with anomaly flags.

- Source: `07_scheme_performance.csv`  |  Rows: 40

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| amfi_code | INTEGER | 0 | Unique AMFI scheme code. Regular and Direct plans of one fund have different codes. |
| scheme_name | TEXT | 0 | Official scheme name including plan and option. |
| fund_house | TEXT | 0 | Asset management company (AMC) that manages the scheme. |
| category | TEXT | 0 | Broad asset class / SEBI category (Equity or Debt) or fund category. |
| plan | TEXT | 0 | Regular (distributor commission, higher cost) or Direct (no commission, lower cost). |
| return_1yr_pct | REAL | 0 | Trailing 1-year return (%). |
| return_3yr_pct | REAL | 0 | Trailing 3-year annualised return (%). |
| return_5yr_pct | REAL | 0 | Trailing 5-year annualised return (%). |
| benchmark_3yr_pct | REAL | 0 | Benchmark's 3-year annualised return (%). |
| alpha | REAL | 0 | Excess return versus the benchmark after adjusting for risk. |
| beta | REAL | 0 | Sensitivity to market moves (1 = moves with the market). |
| sharpe_ratio | REAL | 0 | Return per unit of total risk (higher is better). |
| sortino_ratio | REAL | 0 | Return per unit of downside risk (higher is better). |
| std_dev_ann_pct | REAL | 0 | Annualised standard deviation of returns (volatility, %). |
| max_drawdown_pct | REAL | 0 | Largest peak-to-trough fall (%, negative). |
| aum_crore | INTEGER | 0 | Assets under management in INR crore. |
| expense_ratio_pct | REAL | 0 | Annual fee charged by the fund as a % of assets (total expense ratio). |
| morningstar_rating | INTEGER | 0 | Morningstar star rating, 1 to 5. |
| risk_grade | TEXT | 0 | Risk grade label (Low ... Very High). |
| anomaly_flag | INTEGER | 0 | 1 if any automated validation rule failed for the row. |
| anomaly_reason | TEXT | 37 | Semicolon-separated list of failed validation rules. |

## fact_transactions

Individual investor transactions (SIP / Lumpsum / Redemption) with demographics.

- Source: `08_investor_transactions.csv`  |  Rows: 32,778

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| txn_id | INTEGER | 0 | Surrogate transaction ID generated during cleaning. |
| investor_id | TEXT | 0 | Pseudonymous investor identifier. |
| transaction_date | TEXT | 0 | Date the transaction occurred. |
| amfi_code | INTEGER | 0 | Unique AMFI scheme code. Regular and Direct plans of one fund have different codes. |
| transaction_type | TEXT | 0 | SIP, Lumpsum or Redemption (standardised). |
| amount_inr | INTEGER | 0 | Transaction value in INR (> 0). |
| state | TEXT | 0 | Investor's state. |
| city | TEXT | 0 | Investor's city. |
| city_tier | TEXT | 0 | T30 = top 30 cities, B30 = beyond top 30 (SEBI classification). |
| age_group | TEXT | 0 | Investor age bucket. |
| gender | TEXT | 0 | Investor gender. |
| annual_income_lakh | REAL | 0 | Investor annual income in INR lakh. |
| payment_mode | TEXT | 0 | UPI, Net Banking, Mandate or Cheque. |
| kyc_status | TEXT | 0 | Verified, Pending, Rejected, or Unknown (invalid source value). |

## portfolio_holdings

Scheme portfolio holdings.

- Source: `09_portfolio_holdings.csv`  |  Rows: 322

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| amfi_code | INTEGER | 0 | Unique AMFI scheme code. Regular and Direct plans of one fund have different codes. |
| stock_symbol | TEXT | 0 | See source data (add business definition). |
| stock_name | TEXT | 0 | See source data (add business definition). |
| sector | TEXT | 0 | See source data (add business definition). |
| weight_pct | REAL | 0 | See source data (add business definition). |
| market_value_cr | REAL | 0 | See source data (add business definition). |
| current_price_inr | REAL | 0 | See source data (add business definition). |
| portfolio_date | TEXT | 0 | See source data (add business definition). |

## benchmark_indices

Benchmark index values used to compare fund performance.

- Source: `10_benchmark_indices.csv`  |  Rows: 8,050

| Column | Data type | Nulls | Business definition |
|---|---|---|---|
| date | TEXT | 0 | Observation / snapshot date. |
| index_name | TEXT | 0 | See source data (add business definition). |
| close_value | REAL | 0 | See source data (add business definition). |
