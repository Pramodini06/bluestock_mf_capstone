# Bluestock Mutual Fund Analytics Capstone

End-to-end data engineering and analytics project for the Indian mutual fund industry (AMFI, mfapi.in).

## Day 1: Project setup and data ingestion

### Folder structure
data/raw, data/processed, data/db, notebooks, sql, dashboard, reports, scripts

### How to run
pip install -r requirements.txt
python scripts/data_ingestion.py
python scripts/live_nav_fetch.py

### Scripts
- scripts/data_ingestion.py: loads all 10 CSV datasets, prints shape, dtypes and head, explores the fund master, validates AMFI codes, writes reports/data_quality_summary.txt
- scripts/live_nav_fetch.py: fetches live NAV from mfapi.in for HDFC Top 100 Direct (125497) and 5 bluechip schemes (119551, 120503, 118632, 119092, 120841) and saves raw CSVs in data/raw/

### Data quality summary
- Datasets loaded: [10/10, with row counts]
- fund_master codes missing in nav_history: [none / list]
- Anomalies found: [paste from the summary file]
- Live NAV fetch: [6/6 schemes saved]
