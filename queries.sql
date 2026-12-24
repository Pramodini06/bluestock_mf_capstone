-- Bluestock MF Analytics - 10 analytical queries (SQLite)

-- Q1: Top 5 funds by AUM
SELECT f.scheme_name, f.fund_house, p.aum_crore
FROM fact_performance p
JOIN dim_fund f ON f.amfi_code = p.amfi_code
ORDER BY p.aum_crore DESC
LIMIT 5;

-- Q2: Average NAV per month for each fund
SELECT f.scheme_name, d.year, d.month, ROUND(AVG(n.nav), 4) AS avg_nav
FROM fact_nav n
JOIN dim_fund f ON f.amfi_code = n.amfi_code
JOIN dim_date d ON d.date_key = n.date_key
GROUP BY f.scheme_name, d.year, d.month
ORDER BY f.scheme_name, d.year, d.month;

-- Q3: SIP year-over-year growth (a partial final year will understate growth)
WITH yearly AS (
    SELECT d.year, SUM(t.amount_inr) AS sip_amount, COUNT(*) AS sip_count
    FROM fact_transactions t
    JOIN dim_date d ON d.date_key = t.date_key
    WHERE t.transaction_type = 'SIP'
    GROUP BY d.year
)
SELECT year, sip_amount, sip_count,
       LAG(sip_amount) OVER (ORDER BY year) AS prev_year_amount,
       ROUND(100.0 * (sip_amount - LAG(sip_amount) OVER (ORDER BY year))
             / LAG(sip_amount) OVER (ORDER BY year), 2) AS yoy_growth_pct
FROM yearly
ORDER BY year;

-- Q4: Transactions by state
SELECT state, COUNT(*) AS txn_count, ROUND(SUM(amount_inr), 0) AS total_amount_inr,
       COUNT(DISTINCT investor_id) AS investors
FROM fact_transactions
GROUP BY state
ORDER BY total_amount_inr DESC;

-- Q5: Funds with expense ratio below 1%
SELECT f.scheme_name, f.fund_house, f.plan, f.expense_ratio_pct
FROM dim_fund f
WHERE f.expense_ratio_pct < 1
ORDER BY f.expense_ratio_pct;

-- Q6: AUM growth by fund house (first vs latest snapshot)
WITH bounds AS (
    SELECT fund_house, MIN(date_key) AS first_d, MAX(date_key) AS last_d
    FROM fact_aum GROUP BY fund_house
)
SELECT b.fund_house, a1.aum_crore AS first_aum_crore, a2.aum_crore AS latest_aum_crore,
       ROUND(100.0 * (a2.aum_crore - a1.aum_crore) / a1.aum_crore, 1) AS growth_pct
FROM bounds b
JOIN fact_aum a1 ON a1.fund_house = b.fund_house AND a1.date_key = b.first_d
JOIN fact_aum a2 ON a2.fund_house = b.fund_house AND a2.date_key = b.last_d
ORDER BY growth_pct DESC;

-- Q7: Top 10 funds by 3-year return, with alpha versus benchmark
SELECT f.scheme_name, f.category, p.return_3yr_pct, p.benchmark_3yr_pct,
       ROUND(p.return_3yr_pct - p.benchmark_3yr_pct, 2) AS excess_return_pct, p.alpha
FROM fact_performance p
JOIN dim_fund f ON f.amfi_code = p.amfi_code
ORDER BY p.return_3yr_pct DESC
LIMIT 10;

-- Q8: Transaction mix by city tier (T30 vs B30)
SELECT city_tier, transaction_type, COUNT(*) AS txn_count,
       ROUND(SUM(amount_inr), 0) AS total_amount_inr,
       ROUND(AVG(amount_inr), 0) AS avg_ticket_inr
FROM fact_transactions
GROUP BY city_tier, transaction_type
ORDER BY city_tier, transaction_type;

-- Q9: Net flow (purchases minus redemptions) by fund category
SELECT f.category,
       ROUND(SUM(CASE WHEN t.transaction_type = 'Redemption' THEN 0 ELSE t.amount_inr END), 0) AS inflow_inr,
       ROUND(SUM(CASE WHEN t.transaction_type = 'Redemption' THEN t.amount_inr ELSE 0 END), 0) AS outflow_inr,
       ROUND(SUM(CASE WHEN t.transaction_type = 'Redemption' THEN -t.amount_inr ELSE t.amount_inr END), 0) AS net_flow_inr
FROM fact_transactions t
JOIN dim_fund f ON f.amfi_code = t.amfi_code
GROUP BY f.category
ORDER BY net_flow_inr DESC;

-- Q10: Share of transactions with non-verified KYC, by state
SELECT state, COUNT(*) AS txn_count,
       SUM(CASE WHEN kyc_status <> 'Verified' THEN 1 ELSE 0 END) AS non_verified_txns,
       ROUND(100.0 * SUM(CASE WHEN kyc_status <> 'Verified' THEN 1 ELSE 0 END) / COUNT(*), 2) AS non_verified_pct
FROM fact_transactions
GROUP BY state
ORDER BY non_verified_pct DESC;
