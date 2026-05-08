# SalesIQ – Architecture Notes

## Data model (star schema)

SalesIQ loads the Superstore dataset into a small warehouse-style schema:

- **Fact**: `fact_orders`
  - order line grain (one row per order line)
  - metrics: `sales`, `profit`, `quantity`, `discount`
- **Dimensions**:
  - `dim_date` (order/ship dates)
  - `dim_customer`
  - `dim_product` (category/sub-category/product)
  - `dim_geo` (region/state/city)
  - `dim_ship_mode`
  - `dim_segment`

This structure supports:
- fast filtering by region/category/segment/date
- consistent KPIs across dashboards and API endpoints
- advanced SQL (window functions, cohort-style queries, views)

## Services

- **ETL**: `backend/scripts/load_superstore.py`
  - idempotent dimension inserts (`INSERT IGNORE`)
  - loads facts in chunks for performance
- **API**: `backend/app/main.py`
  - service layer provides reusable query patterns
- **Forecasting**: `forecasting/prophet_forecaster.py`
  - monthly series forecast with confidence intervals
- **Insights**: `analytics/insights_engine.py`
  - converts KPI deltas/mix into executive narrative

