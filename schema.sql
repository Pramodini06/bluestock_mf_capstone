-- Bluestock Mutual Fund Analytics - SQLite star schema
-- Dimensions: dim_fund, dim_date | Facts: fact_nav, fact_transactions, fact_performance, fact_aum
PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS fact_aum;
DROP TABLE IF EXISTS fact_performance;
DROP TABLE IF EXISTS fact_transactions;
DROP TABLE IF EXISTS fact_nav;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_fund;

CREATE TABLE dim_fund (
    amfi_code          INTEGER PRIMARY KEY,
    fund_house         TEXT    NOT NULL,
    scheme_name        TEXT    NOT NULL,
    category           TEXT    NOT NULL,
    sub_category       TEXT,
    plan               TEXT    CHECK (plan IN ('Regular', 'Direct')),
    launch_date        TEXT,
    benchmark          TEXT,
    expense_ratio_pct  REAL    CHECK (expense_ratio_pct >= 0),
    exit_load_pct      REAL,
    min_sip_amount     INTEGER,
    min_lumpsum_amount INTEGER,
    fund_manager       TEXT,
    risk_category      TEXT,
    sebi_category_code TEXT
);

CREATE TABLE dim_date (
    date_key     INTEGER PRIMARY KEY,          -- YYYYMMDD
    full_date    TEXT    NOT NULL UNIQUE,      -- YYYY-MM-DD
    year         INTEGER NOT NULL,
    quarter      INTEGER NOT NULL,
    month        INTEGER NOT NULL,
    month_name   TEXT    NOT NULL,
    day          INTEGER NOT NULL,
    day_of_week  INTEGER NOT NULL,             -- 0 = Monday
    day_name     TEXT    NOT NULL,
    is_weekend   INTEGER NOT NULL CHECK (is_weekend IN (0, 1)),
    fiscal_year  TEXT    NOT NULL              -- Indian FY, e.g. FY2024-25
);

CREATE TABLE fact_nav (
    nav_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    amfi_code  INTEGER NOT NULL,
    date_key   INTEGER NOT NULL,
    nav        REAL    NOT NULL CHECK (nav > 0),
    is_filled  INTEGER NOT NULL DEFAULT 0 CHECK (is_filled IN (0, 1)),  -- 1 = forward-filled
    UNIQUE (amfi_code, date_key),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date_key)  REFERENCES dim_date (date_key)
);

CREATE TABLE fact_transactions (
    txn_id             INTEGER PRIMARY KEY,
    investor_id        TEXT    NOT NULL,
    date_key           INTEGER NOT NULL,
    amfi_code          INTEGER NOT NULL,
    transaction_type   TEXT    NOT NULL CHECK (transaction_type IN ('SIP', 'Lumpsum', 'Redemption')),
    amount_inr         REAL    NOT NULL CHECK (amount_inr > 0),
    state              TEXT,
    city               TEXT,
    city_tier          TEXT,
    age_group          TEXT,
    gender             TEXT,
    annual_income_lakh REAL,
    payment_mode       TEXT,
    kyc_status         TEXT    NOT NULL CHECK (kyc_status IN ('Verified', 'Pending', 'Rejected', 'Unknown')),
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code),
    FOREIGN KEY (date_key)  REFERENCES dim_date (date_key)
);

CREATE TABLE fact_performance (
    amfi_code          INTEGER PRIMARY KEY,
    return_1yr_pct     REAL,
    return_3yr_pct     REAL,
    return_5yr_pct     REAL,
    benchmark_3yr_pct  REAL,
    alpha              REAL,
    beta               REAL,
    sharpe_ratio       REAL,
    sortino_ratio      REAL,
    std_dev_ann_pct    REAL,
    max_drawdown_pct   REAL,
    aum_crore          REAL,
    expense_ratio_pct  REAL,
    morningstar_rating INTEGER,
    risk_grade         TEXT,
    anomaly_flag       INTEGER NOT NULL DEFAULT 0 CHECK (anomaly_flag IN (0, 1)),
    anomaly_reason     TEXT,
    FOREIGN KEY (amfi_code) REFERENCES dim_fund (amfi_code)
);

CREATE TABLE fact_aum (
    aum_id         INTEGER PRIMARY KEY AUTOINCREMENT,
    date_key       INTEGER NOT NULL,
    fund_house     TEXT    NOT NULL,
    aum_lakh_crore REAL,
    aum_crore      REAL    NOT NULL,
    num_schemes    INTEGER,
    UNIQUE (date_key, fund_house),
    FOREIGN KEY (date_key) REFERENCES dim_date (date_key)
);

CREATE INDEX idx_nav_date      ON fact_nav (date_key);
CREATE INDEX idx_txn_fund      ON fact_transactions (amfi_code);
CREATE INDEX idx_txn_date      ON fact_transactions (date_key);
CREATE INDEX idx_txn_state     ON fact_transactions (state);
CREATE INDEX idx_dimfund_house ON dim_fund (fund_house);
