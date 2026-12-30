-- MySQL 8.0.19+ schema. The database itself is created by src/database.py
-- using DB_NAME from .env. Safe to run again because of IF NOT EXISTS.
CREATE TABLE IF NOT EXISTS customers (
    customer_id VARCHAR(10) PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id   VARCHAR(20) PRIMARY KEY,   -- primary key blocks duplicates
    customer_id      VARCHAR(10)   NOT NULL,
    transaction_date DATE          NOT NULL,
    txn_month        CHAR(7)       NOT NULL,
    amount           DECIMAL(12,2) NOT NULL,
    signed_amount    DECIMAL(12,2) NOT NULL,    -- negative for refunds
    category         VARCHAR(30)   NOT NULL,
    merchant         VARCHAR(60)   NOT NULL,
    city             VARCHAR(40)   NOT NULL,
    transaction_type VARCHAR(10)   NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id),
    INDEX idx_customer_date (customer_id, transaction_date),
    INDEX idx_month_category (txn_month, category)
);

CREATE TABLE IF NOT EXISTS customer_rfm (
    customer_id  VARCHAR(10) PRIMARY KEY,
    frequency    INT           NOT NULL,
    monetary     DECIMAL(14,2) NOT NULL,
    recency_days INT           NOT NULL,
    r_score      INT           NOT NULL,
    f_score      INT           NOT NULL,
    m_score      INT           NOT NULL,
    segment      VARCHAR(30)   NOT NULL,
    FOREIGN KEY (customer_id) REFERENCES customers (customer_id)
);
