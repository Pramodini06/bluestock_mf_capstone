# Cleaning report

- fund_master: 40 -> 40 rows; duplicate codes removed: 0; expense ratio outside 0.1-2.5%: 0
- nav_history: 46000 source rows; duplicates removed: 0; invalid NAV (<=0/NaN) replaced: 0; orphan codes removed: 0; forward-filled calendar days added: 18320; final rows: 64320
- investor_transactions: 32778 source rows; rejected: 0; exact duplicates removed: 0; invalid KYC values set to 'Unknown': 0; final rows: 32778
  transaction_type counts: {'SIP': 19716, 'Lumpsum': 8095, 'Redemption': 4967}
  kyc_status counts: {'Verified': 30146, 'Pending': 2632}
- scheme_performance: 40 -> 40 rows; non-numeric values coerced to NaN: 0; flagged anomalies: 3
  - 120507 ICICI Pru Liquid Fund - Regular - Growth: sharpe_implausible_(>3);sortino_implausible_(>6)
  - 120844 Kotak Liquid Fund - Regular - Growth: sharpe_implausible_(>3);sortino_implausible_(>6)
  - 101208 ABSL Liquid Fund - Regular - Growth: sharpe_implausible_(>3);sortino_implausible_(>6)
- aum_by_fund_house: 90 -> 90 rows; exact duplicates removed: 0; null cells: 0
- aum_by_fund_house: rows where aum_crore != aum_lakh_crore x 1,00,000: 0
- monthly_sip_inflows: 48 -> 48 rows; exact duplicates removed: 0; null cells: 12
- category_inflows: 144 -> 144 rows; exact duplicates removed: 0; null cells: 0
- industry_folio_count: 21 -> 21 rows; exact duplicates removed: 0; null cells: 0
- portfolio_holdings: 322 -> 322 rows; exact duplicates removed: 0; null cells: 0
- benchmark_indices: 8050 -> 8050 rows; exact duplicates removed: 0; null cells: 0