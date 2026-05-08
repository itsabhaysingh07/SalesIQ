-- SalesIQ MySQL 8+ schema (star schema)
-- Run with a MySQL client, or via the ETL loader script.

CREATE DATABASE IF NOT EXISTS salesiq CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
USE salesiq;

-- Dimensions
CREATE TABLE IF NOT EXISTS dim_date (
  date_id INT PRIMARY KEY,             -- YYYYMMDD
  dt DATE NOT NULL,
  year SMALLINT NOT NULL,
  quarter TINYINT NOT NULL,
  month TINYINT NOT NULL,
  month_name VARCHAR(12) NOT NULL,
  month_start DATE NOT NULL,
  week_of_year TINYINT NOT NULL,
  day_of_month TINYINT NOT NULL,
  day_name VARCHAR(10) NOT NULL,
  is_weekend TINYINT(1) NOT NULL,
  UNIQUE KEY uq_dim_date_dt (dt),
  KEY idx_dim_date_month_start (month_start)
);

CREATE TABLE IF NOT EXISTS dim_customer (
  customer_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  customer_name VARCHAR(255) NOT NULL,
  UNIQUE KEY uq_customer_name (customer_name)
);

CREATE TABLE IF NOT EXISTS dim_segment (
  segment_id INT AUTO_INCREMENT PRIMARY KEY,
  segment VARCHAR(64) NOT NULL,
  UNIQUE KEY uq_segment (segment)
);

CREATE TABLE IF NOT EXISTS dim_ship_mode (
  ship_mode_id INT AUTO_INCREMENT PRIMARY KEY,
  ship_mode VARCHAR(64) NOT NULL,
  UNIQUE KEY uq_ship_mode (ship_mode)
);

CREATE TABLE IF NOT EXISTS dim_geo (
  geo_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  region VARCHAR(64) NOT NULL,
  state VARCHAR(128) NULL,
  city VARCHAR(128) NULL,
  UNIQUE KEY uq_geo_nk (region, state, city),
  KEY idx_geo_region (region),
  KEY idx_geo_state (state)
);

CREATE TABLE IF NOT EXISTS dim_product (
  product_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  product_name VARCHAR(255) NOT NULL,
  category VARCHAR(64) NOT NULL,
  sub_category VARCHAR(64) NOT NULL,
  UNIQUE KEY uq_product_nk (product_name, category, sub_category),
  KEY idx_product_category (category),
  KEY idx_product_sub_category (sub_category)
);

-- Facts
CREATE TABLE IF NOT EXISTS fact_orders (
  order_line_id BIGINT AUTO_INCREMENT PRIMARY KEY,
  order_id VARCHAR(32) NOT NULL,
  order_date_id INT NOT NULL,
  ship_date_id INT NULL,
  customer_id BIGINT NOT NULL,
  product_id BIGINT NOT NULL,
  geo_id BIGINT NOT NULL,
  ship_mode_id INT NULL,
  segment_id INT NULL,
  quantity INT NOT NULL,
  discount DECIMAL(6,4) NOT NULL,
  sales DECIMAL(14,2) NOT NULL,
  profit DECIMAL(14,2) NOT NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  KEY idx_fact_order_date (order_date_id),
  KEY idx_fact_geo (geo_id),
  KEY idx_fact_product (product_id),
  KEY idx_fact_customer (customer_id),
  KEY idx_fact_order_id (order_id),
  CONSTRAINT fk_fact_order_date FOREIGN KEY (order_date_id) REFERENCES dim_date(date_id),
  CONSTRAINT fk_fact_ship_date FOREIGN KEY (ship_date_id) REFERENCES dim_date(date_id),
  CONSTRAINT fk_fact_customer FOREIGN KEY (customer_id) REFERENCES dim_customer(customer_id),
  CONSTRAINT fk_fact_product FOREIGN KEY (product_id) REFERENCES dim_product(product_id),
  CONSTRAINT fk_fact_geo FOREIGN KEY (geo_id) REFERENCES dim_geo(geo_id),
  CONSTRAINT fk_fact_ship_mode FOREIGN KEY (ship_mode_id) REFERENCES dim_ship_mode(ship_mode_id),
  CONSTRAINT fk_fact_segment FOREIGN KEY (segment_id) REFERENCES dim_segment(segment_id)
);

-- Helpful analytic views
CREATE OR REPLACE VIEW vw_monthly_sales AS
SELECT
  d.month_start AS month_start,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit,
  COUNT(DISTINCT f.order_id) AS orders,
  CASE WHEN SUM(f.sales) = 0 THEN 0 ELSE SUM(f.profit) / SUM(f.sales) END AS profit_margin
FROM fact_orders f
JOIN dim_date d ON d.date_id = f.order_date_id
GROUP BY d.month_start;

CREATE OR REPLACE VIEW vw_category_mix AS
SELECT
  p.category,
  SUM(f.sales) AS revenue,
  SUM(f.profit) AS profit,
  COUNT(DISTINCT f.order_id) AS orders
FROM fact_orders f
JOIN dim_product p ON p.product_id = f.product_id
GROUP BY p.category;

