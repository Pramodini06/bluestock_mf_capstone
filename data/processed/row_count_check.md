# Row count verification

| Dataset | Source CSV | Cleaned CSV | SQLite table | DB rows | Match |
|---|---|---|---|---|---|
| fund_master | 40 | 40 | dim_fund | 40 | yes |
| nav_history | 46000 | 64320 | fact_nav | 64320 | yes |
| aum_by_fund_house | 90 | 90 | fact_aum | 90 | yes |
| scheme_performance | 40 | 40 | fact_performance | 40 | yes |
| investor_transactions | 32778 | 32778 | fact_transactions | 32778 | yes |
| monthly_sip_inflows | 48 | 48 | monthly_sip_inflows | 48 | yes |
| category_inflows | 144 | 144 | category_inflows | 144 | yes |
| industry_folio_count | 21 | 21 | industry_folio_count | 21 | yes |
| portfolio_holdings | 322 | 322 | portfolio_holdings | 322 | yes |
| benchmark_indices | 8050 | 8050 | benchmark_indices | 8050 | yes |

Cleaned vs DB must match. Source vs cleaned can differ: nav_history gains forward-filled weekend/holiday rows; duplicates/invalid rows are removed.
Foreign key violations: 0