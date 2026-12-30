-- Each query starts with "-- name: ..." and ends with a semicolon.

-- name: monthly_trend
-- Month-over-month change using LAG.
WITH monthly AS (
    SELECT txn_month, SUM(signed_amount) AS net_spend
    FROM transactions
    GROUP BY txn_month
)
SELECT txn_month, net_spend,
       ROUND(100.0 * (net_spend - LAG(net_spend) OVER (ORDER BY txn_month))
             / NULLIF(LAG(net_spend) OVER (ORDER BY txn_month), 0), 2) AS mom_change_pct
FROM monthly
ORDER BY txn_month;

-- name: top_categories_per_month
-- Top 3 categories in every month using RANK.
WITH totals AS (
    SELECT txn_month, category, SUM(signed_amount) AS net_spend
    FROM transactions
    GROUP BY txn_month, category
), ranked AS (
    SELECT txn_month, category, net_spend,
           RANK() OVER (PARTITION BY txn_month ORDER BY net_spend DESC) AS position_no
    FROM totals
)
SELECT txn_month, category, net_spend, position_no
FROM ranked
WHERE position_no <= 3
ORDER BY txn_month, position_no;

-- name: category_share
-- SUM() OVER () gives the grand total without a second query.
WITH totals AS (
    SELECT category, SUM(signed_amount) AS net_spend
    FROM transactions
    GROUP BY category
)
SELECT category, net_spend,
       ROUND(100.0 * net_spend / SUM(net_spend) OVER (), 2) AS share_pct
FROM totals
ORDER BY net_spend DESC;

-- name: customer_metrics
-- Per-customer totals, average purchase and spending quartile (1 = highest).
WITH metrics AS (
    SELECT customer_id,
           SUM(CASE WHEN transaction_type = 'purchase' THEN 1 ELSE 0 END) AS purchases,
           SUM(signed_amount) AS net_spend,
           ROUND(AVG(CASE WHEN transaction_type = 'purchase' THEN amount END), 2) AS avg_purchase,
           COUNT(DISTINCT txn_month) AS active_months,
           MAX(transaction_date) AS last_transaction
    FROM transactions
    GROUP BY customer_id
)
SELECT customer_id, purchases, net_spend, avg_purchase, active_months, last_transaction,
       NTILE(4) OVER (ORDER BY net_spend DESC) AS spend_quartile
FROM metrics
ORDER BY net_spend DESC, customer_id;

-- name: top_customers_per_city
WITH totals AS (
    SELECT city, customer_id, SUM(signed_amount) AS net_spend
    FROM transactions
    WHERE city <> 'Unknown'
    GROUP BY city, customer_id
), ranked AS (
    SELECT city, customer_id, net_spend,
           ROW_NUMBER() OVER (PARTITION BY city ORDER BY net_spend DESC, customer_id) AS position_no
    FROM totals
)
SELECT city, customer_id, net_spend, position_no
FROM ranked
WHERE position_no <= 5
ORDER BY city, position_no;

-- name: customer_running_total
-- Cumulative monthly spend for each customer.
WITH monthly AS (
    SELECT customer_id, txn_month, SUM(signed_amount) AS net_spend
    FROM transactions
    GROUP BY customer_id, txn_month
)
SELECT customer_id, txn_month, net_spend,
       SUM(net_spend) OVER (PARTITION BY customer_id ORDER BY txn_month) AS running_total
FROM monthly
ORDER BY customer_id, txn_month;
