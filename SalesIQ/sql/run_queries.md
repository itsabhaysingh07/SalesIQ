# SalesIQ – Executive SQL Query Pack (Copy/Paste Ready)

These queries are designed for **stakeholder-ready insights** (Executive, Regional, Product, Customer, Forecast readiness) and map directly to the SalesIQ schema.

Prereq:

```sql
USE salesiq;
```

---

## Common filter pattern

Most queries can be constrained by adding any combination of:

```sql
WHERE d.dt BETWEEN '2017-01-01' AND '2017-12-31'
  AND g.region IN ('West','East')
  AND p.category IN ('Technology')
  AND s.segment IN ('Consumer')
```

Notes:
- `d` is `dim_date` (order date join)
- `g` is `dim_geo`
- `p` is `dim_product`
- `s` is `dim_segment`

---

## 1) Executive KPI snapshot (Revenue / Profit / Orders / Margin)

```sql
SELECT
  SUM(f.sales) AS total_revenue,
  SUM(f.profit) AS total_profit,
  COUNT(DISTINCT f.order_id) AS total_orders,
  CASE WHEN SUM(f.sales)=0 THEN 0 ELSE SUM(f.profit)/SUM(f.sales) END AS profit_margin
FROM fact_orders f
JOIN dim_date d ON d.date_id = f.order_date_id
JOIN dim_geo g ON g.geo_id = f.geo_id
JOIN dim_product p ON p.product_id = f.product_id
LEFT JOIN dim_segment s ON s.segment_id = f.segment_id;
```

---

## 2) Monthly revenue trend + MoM growth %

```sql
WITH m AS (
  SELECT d.month_start, SUM(f.sales) AS revenue
  FROM fact_orders f
  JOIN dim_date d ON d.date_id = f.order_date_id
  GROUP BY d.month_start
)
SELECT
  month_start,
  revenue,
  (revenue - LAG(revenue) OVER (ORDER BY month_start))
    / NULLIF(LAG(revenue) OVER (ORDER BY month_start), 0) AS mom_growth
FROM m
ORDER BY month_start;
```

---

## 3) Executive “what changed?”: Top regions by negative MoM delta

```sql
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
```

---

## 4) Regional scorecard (Revenue / Profit / Margin)

```sql
SELECT
  g.region,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit,
  CASE WHEN SUM(f.sales)=0 THEN 0 ELSE SUM(f.profit)/SUM(f.sales) END AS margin
FROM fact_orders f
JOIN dim_geo g ON g.geo_id = f.geo_id
GROUP BY g.region
ORDER BY revenue DESC;
```

---

## 5) State heatmap extract (Revenue / Profit / Margin)

```sql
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
```

---

## 6) Category contribution to profit (mix)

```sql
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
```

---

## 7) Top 10 products by profit (executive “winners”)

```sql
SELECT
  p.category, p.sub_category, p.product_name,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit
FROM fact_orders f
JOIN dim_product p ON p.product_id = f.product_id
GROUP BY p.category, p.sub_category, p.product_name
ORDER BY profit DESC
LIMIT 10;
```

---

## 8) Bottom 10 products by profit (fix list)

```sql
SELECT
  p.category, p.sub_category, p.product_name,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit
FROM fact_orders f
JOIN dim_product p ON p.product_id = f.product_id
GROUP BY p.category, p.sub_category, p.product_name
ORDER BY profit ASC
LIMIT 10;
```

---

## 9) Discount effectiveness (margin by discount bucket)

```sql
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
```

---

## 10) Customer concentration (Top 10 revenue share)

```sql
WITH cust AS (
  SELECT c.customer_name, SUM(f.sales) AS revenue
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
```

---

## 11) New vs returning revenue by month (retention signal)

```sql
WITH first_month AS (
  SELECT
    f.customer_id,
    MIN(d.month_start) AS first_month_start
  FROM fact_orders f
  JOIN dim_date d ON d.date_id = f.order_date_id
  GROUP BY f.customer_id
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
```

---

## 12) Shipping performance proxy (avg ship days by ship mode)

```sql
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
```

---

## Where the full library lives

- **Schema**: `sql/schema.sql`
- **Full advanced set (22 queries)**: `sql/advanced_queries.sql`

