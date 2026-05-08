-- SalesIQ: 20+ advanced business queries for MySQL 8+
USE salesiq;

-- 1) Executive KPI snapshot (current filtered period: all-time)
SELECT
  SUM(sales) AS total_revenue,
  SUM(profit) AS total_profit,
  COUNT(DISTINCT order_id) AS total_orders,
  CASE WHEN SUM(sales)=0 THEN 0 ELSE SUM(profit)/SUM(sales) END AS profit_margin
FROM fact_orders;

-- 2) Monthly revenue + MoM growth (CTE + window)
WITH m AS (
  SELECT d.month_start, SUM(f.sales) AS revenue
  FROM fact_orders f
  JOIN dim_date d ON d.date_id = f.order_date_id
  GROUP BY d.month_start
)
SELECT
  month_start,
  revenue,
  (revenue - LAG(revenue) OVER (ORDER BY month_start)) / NULLIF(LAG(revenue) OVER (ORDER BY month_start), 0) AS mom_growth
FROM m
ORDER BY month_start;

-- 3) Rolling 3-month revenue (window frame)
WITH m AS (
  SELECT d.month_start, SUM(f.sales) AS revenue
  FROM fact_orders f
  JOIN dim_date d ON d.date_id = f.order_date_id
  GROUP BY d.month_start
)
SELECT
  month_start,
  revenue,
  SUM(revenue) OVER (ORDER BY month_start ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS rolling_3m_revenue
FROM m
ORDER BY month_start;

-- 4) Region ranking by revenue (RANK)
SELECT
  g.region,
  SUM(f.sales) AS revenue,
  RANK() OVER (ORDER BY SUM(f.sales) DESC) AS revenue_rank
FROM fact_orders f
JOIN dim_geo g ON g.geo_id = f.geo_id
GROUP BY g.region;

-- 5) State heatmap: revenue and profit by state (conditional aggregation ready)
SELECT
  g.state,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit,
  CASE WHEN SUM(f.sales)=0 THEN 0 ELSE SUM(f.profit)/SUM(f.sales) END AS margin
FROM fact_orders f
JOIN dim_geo g ON g.geo_id = f.geo_id
WHERE g.state IS NOT NULL
GROUP BY g.state
ORDER BY revenue DESC;

-- 6) Top 10 products by profit (join + order)
SELECT
  p.category, p.sub_category, p.product_name,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit
FROM fact_orders f
JOIN dim_product p ON p.product_id = f.product_id
GROUP BY p.category, p.sub_category, p.product_name
ORDER BY profit DESC
LIMIT 10;

-- 7) Worst 10 products by profit (loss makers)
SELECT
  p.category, p.sub_category, p.product_name,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit
FROM fact_orders f
JOIN dim_product p ON p.product_id = f.product_id
GROUP BY p.category, p.sub_category, p.product_name
ORDER BY profit ASC
LIMIT 10;

-- 8) Category trend: monthly revenue by category (CTE)
WITH base AS (
  SELECT
    d.month_start,
    p.category,
    SUM(f.sales) AS revenue
  FROM fact_orders f
  JOIN dim_date d ON d.date_id = f.order_date_id
  JOIN dim_product p ON p.product_id = f.product_id
  GROUP BY d.month_start, p.category
)
SELECT * FROM base ORDER BY month_start, category;

-- 9) Customer concentration: top 10 customers revenue share (subquery)
WITH cust AS (
  SELECT
    c.customer_name,
    SUM(f.sales) AS revenue
  FROM fact_orders f
  JOIN dim_customer c ON c.customer_id = f.customer_id
  GROUP BY c.customer_name
),
tot AS (SELECT SUM(revenue) AS total_revenue FROM cust)
SELECT
  customer_name,
  revenue,
  revenue / NULLIF((SELECT total_revenue FROM tot), 0) AS revenue_share
FROM cust
ORDER BY revenue DESC
LIMIT 10;

-- 10) "Repeat customers" count: customers with 2+ distinct order_ids
SELECT
  COUNT(*) AS repeat_customers
FROM (
  SELECT customer_id
  FROM fact_orders
  GROUP BY customer_id
  HAVING COUNT(DISTINCT order_id) >= 2
) x;

-- 11) CLV approximation: revenue per customer, first/last order dates
SELECT
  c.customer_name,
  SUM(f.sales) AS lifetime_revenue,
  SUM(f.profit) AS lifetime_profit,
  MIN(d.dt) AS first_order_date,
  MAX(d.dt) AS last_order_date,
  COUNT(DISTINCT f.order_id) AS orders
FROM fact_orders f
JOIN dim_customer c ON c.customer_id = f.customer_id
JOIN dim_date d ON d.date_id = f.order_date_id
GROUP BY c.customer_name
ORDER BY lifetime_revenue DESC;

-- 12) Discount effectiveness: revenue/profit by discount bucket
SELECT
  CASE
    WHEN discount = 0 THEN '0%'
    WHEN discount <= 0.10 THEN '0-10%'
    WHEN discount <= 0.20 THEN '10-20%'
    WHEN discount <= 0.40 THEN '20-40%'
    ELSE '40%+'
  END AS discount_bucket,
  SUM(sales) AS revenue,
  SUM(profit) AS profit,
  CASE WHEN SUM(sales)=0 THEN 0 ELSE SUM(profit)/SUM(sales) END AS margin
FROM fact_orders
GROUP BY discount_bucket
ORDER BY revenue DESC;

-- 13) Segment performance: revenue/profit/margin by segment
SELECT
  s.segment,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit,
  CASE WHEN SUM(f.sales)=0 THEN 0 ELSE SUM(f.profit)/SUM(f.sales) END AS margin
FROM fact_orders f
JOIN dim_segment s ON s.segment_id = f.segment_id
GROUP BY s.segment
ORDER BY revenue DESC;

-- 14) Ship mode SLA proxy: avg days between order and ship (date join)
SELECT
  sm.ship_mode,
  AVG(DATEDIFF(sd.dt, od.dt)) AS avg_ship_days
FROM fact_orders f
JOIN dim_ship_mode sm ON sm.ship_mode_id = f.ship_mode_id
JOIN dim_date od ON od.date_id = f.order_date_id
JOIN dim_date sd ON sd.date_id = f.ship_date_id
WHERE f.ship_date_id IS NOT NULL
GROUP BY sm.ship_mode
ORDER BY avg_ship_days;

-- 15) Region x category matrix: revenue (pivot-ish)
SELECT
  g.region,
  SUM(CASE WHEN p.category='Furniture' THEN f.sales ELSE 0 END) AS furniture_revenue,
  SUM(CASE WHEN p.category='Office Supplies' THEN f.sales ELSE 0 END) AS office_supplies_revenue,
  SUM(CASE WHEN p.category='Technology' THEN f.sales ELSE 0 END) AS technology_revenue
FROM fact_orders f
JOIN dim_geo g ON g.geo_id = f.geo_id
JOIN dim_product p ON p.product_id = f.product_id
GROUP BY g.region;

-- 16) Profitability outliers by state (z-score via window stats)
WITH st AS (
  SELECT g.state, SUM(f.profit) AS profit
  FROM fact_orders f
  JOIN dim_geo g ON g.geo_id = f.geo_id
  WHERE g.state IS NOT NULL
  GROUP BY g.state
),
stats AS (
  SELECT
    AVG(profit) AS mu,
    STDDEV_SAMP(profit) AS sigma
  FROM st
)
SELECT
  st.state,
  st.profit,
  (st.profit - stats.mu) / NULLIF(stats.sigma, 0) AS z_score
FROM st
CROSS JOIN stats
ORDER BY ABS(z_score) DESC
LIMIT 15;

-- 17) New vs returning revenue by month (cohort-style)
WITH first_month AS (
  SELECT
    customer_id,
    MIN(d.month_start) AS first_month_start
  FROM fact_orders f
  JOIN dim_date d ON d.date_id = f.order_date_id
  GROUP BY customer_id
),
orders_m AS (
  SELECT
    d.month_start,
    f.customer_id,
    SUM(f.sales) AS revenue
  FROM fact_orders f
  JOIN dim_date d ON d.date_id = f.order_date_id
  GROUP BY d.month_start, f.customer_id
)
SELECT
  o.month_start,
  SUM(CASE WHEN fm.first_month_start = o.month_start THEN o.revenue ELSE 0 END) AS new_customer_revenue,
  SUM(CASE WHEN fm.first_month_start < o.month_start THEN o.revenue ELSE 0 END) AS returning_customer_revenue
FROM orders_m o
JOIN first_month fm ON fm.customer_id = o.customer_id
GROUP BY o.month_start
ORDER BY o.month_start;

-- 18) Top sub-categories within each category (ROW_NUMBER partition)
WITH sc AS (
  SELECT
    p.category,
    p.sub_category,
    SUM(f.sales) AS revenue
  FROM fact_orders f
  JOIN dim_product p ON p.product_id = f.product_id
  GROUP BY p.category, p.sub_category
),
r AS (
  SELECT
    *,
    ROW_NUMBER() OVER (PARTITION BY category ORDER BY revenue DESC) AS rn
  FROM sc
)
SELECT category, sub_category, revenue
FROM r
WHERE rn <= 3
ORDER BY category, revenue DESC;

-- 19) Monthly profit margin trend by region
SELECT
  d.month_start,
  g.region,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit,
  CASE WHEN SUM(f.sales)=0 THEN 0 ELSE SUM(f.profit)/SUM(f.sales) END AS margin
FROM fact_orders f
JOIN dim_date d ON d.date_id = f.order_date_id
JOIN dim_geo g ON g.geo_id = f.geo_id
GROUP BY d.month_start, g.region
ORDER BY d.month_start, g.region;

-- 20) Basket-level metric: avg order value (AOV) by segment (subquery)
WITH per_order AS (
  SELECT
    order_id,
    segment_id,
    SUM(sales) AS order_revenue
  FROM fact_orders
  GROUP BY order_id, segment_id
)
SELECT
  s.segment,
  AVG(p.order_revenue) AS avg_order_value
FROM per_order p
JOIN dim_segment s ON s.segment_id = p.segment_id
GROUP BY s.segment
ORDER BY avg_order_value DESC;

-- 21) Contribution: category share of total profit
WITH c AS (
  SELECT p.category, SUM(f.profit) AS profit
  FROM fact_orders f
  JOIN dim_product p ON p.product_id = f.product_id
  GROUP BY p.category
),
t AS (SELECT SUM(profit) AS total_profit FROM c)
SELECT
  c.category,
  c.profit,
  c.profit / NULLIF((SELECT total_profit FROM t), 0) AS profit_share
FROM c
ORDER BY c.profit DESC;

-- 22) "At-risk" region: largest negative MoM revenue change
WITH m AS (
  SELECT g.region, d.month_start, SUM(f.sales) AS revenue
  FROM fact_orders f
  JOIN dim_geo g ON g.geo_id = f.geo_id
  JOIN dim_date d ON d.date_id = f.order_date_id
  GROUP BY g.region, d.month_start
),
delta AS (
  SELECT
    region,
    month_start,
    revenue,
    revenue - LAG(revenue) OVER (PARTITION BY region ORDER BY month_start) AS mom_delta
  FROM m
)
SELECT *
FROM delta
WHERE mom_delta IS NOT NULL
ORDER BY mom_delta ASC
LIMIT 10;

