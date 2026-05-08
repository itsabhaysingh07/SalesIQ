# SalesIQ – Intelligent Sales Analytics & Forecasting Platform

SalesIQ is an **enterprise-grade sales analytics, KPI tracking, and forecasting platform** built to showcase end-to-end BI engineering: **MySQL (advanced SQL)** → **FastAPI analytics services** → **Streamlit executive dashboards** → **Prophet forecasting** → **consulting-grade narrative insights**.

It is designed to look and feel like a real internal analytics product you would ship in a Business Technology / Analytics Consulting environment.

---

## Why this project is “BTSA-ready”

- **Analytics engineering**: robust ETL + a normalized warehouse-style schema (dimensions + facts)
- **Advanced SQL**: CTEs, window functions, views, ranking, cohort-style queries, subqueries
- **Product thinking**: stakeholder-friendly KPIs, drill-downs, and executive narrative insights
- **Forecasting**: Prophet monthly forecasting with uncertainty intervals + decomposition visuals
- **Clean architecture**: modular, testable Python packages (no monolith scripts)

---

## Tech stack (strict)

- **Frontend**: Streamlit, Plotly
- **Backend**: FastAPI (Python)
- **Database**: MySQL 8+
- **Analytics**: Pandas, NumPy
- **Forecasting**: Prophet
- **ORM / Connector**: SQLAlchemy, mysql-connector-python

---

## Architecture (high level)

1. **ETL** (`backend/scripts/load_superstore.py`)
   - Reads `data/superstore.csv`
   - Cleans and standardizes columns (dates, numerics, strings)
   - Loads into a **star schema** in MySQL:
     - `fact_orders` (order line facts)
     - `dim_date`, `dim_customer`, `dim_product`, `dim_geo`, `dim_ship_mode`, `dim_segment`
2. **FastAPI** (`backend/app`)
   - `/kpis`, `/sales`, `/products`, `/customers`, `/forecast`, `/insights`
   - Consistent filters: date range, region, category, segment, etc.
3. **Dashboard** (`dashboard/`)
   - Multi-page Streamlit app with consulting-style UI
   - KPI cards + interactive Plotly charts + drilldowns
4. **Forecasting** (`forecasting/`)
   - Prophet-based monthly revenue forecast
   - Trend/seasonality decomposition and confidence intervals
5. **Insights** (`analytics/insights_engine.py`)
   - KPI deltas, mix contribution, concentration, anomalies
   - Converts results into executive-ready statements

---

## Project structure

```
SalesIQ/
├── data/                 # Put superstore.csv here
├── sql/                  # schema + advanced queries (20+)
├── backend/              # FastAPI + DB + ETL
├── dashboard/            # Streamlit multi-page app
├── forecasting/          # Prophet reusable module
├── analytics/            # KPI, segmentation, insights logic
├── notebooks/            # optional exploration notebooks
├── screenshots/          # dashboard screenshots placeholders
├── docs/                 # technical docs (optional)
├── requirements.txt
├── README.md
├── .gitignore
└── main.py               # convenience runner
```

---

## MySQL schema & advanced SQL

- **Schema**: `sql/schema.sql`
- **Advanced business queries (20+)**: `sql/advanced_queries.sql`

SQL patterns used:
- **CTEs** (including multi-CTE pipelines)
- **Window functions**: `ROW_NUMBER`, `RANK`, rolling sums, MoM growth
- **Views** for reusable executive metrics
- **Subqueries** and **conditional aggregation**
- **Joins** across dimensions and facts

---

## Setup (local, end-to-end)

### 1) Prerequisites
- Python 3.10+ recommended
- MySQL 8+ running locally
- A Superstore/Global Superstore CSV at: `SalesIQ/data/superstore.csv`

### 2) Create a virtual environment and install deps

From the repo root:

```bash
cd SalesIQ
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3) Configure environment variables

Create `SalesIQ/.env`:

```bash
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_password
MYSQL_DATABASE=salesiq

# optional tuning
SALESIQ_TZ=UTC
```

### 4) Create schema + load the dataset

```bash
python main.py load
```

This will:
- create the MySQL schema (idempotent)
- clean `data/superstore.csv`
- load dimensions and facts

### 5) Run the API

```bash
python main.py api
```

API docs:
- Swagger UI at `http://127.0.0.1:8000/docs`

### 6) Run the dashboard

```bash
python main.py dashboard
```

Streamlit runs at:
- `http://localhost:8501`

---

## Dashboard pages

1. **Executive Summary**
   - Revenue, profit, orders, margin, growth, forecast headline
2. **Regional Analytics**
   - Region performance, state heatmaps, geographic trends
3. **Product Analytics**
   - Best/worst products, category/sub-category trends
4. **Customer Intelligence**
   - Repeat customers, CLV approximation, concentration analysis
5. **Forecasting**
   - Prophet forecast, confidence intervals, decomposition
6. **AI Insights**
   - Executive narrative insights generated from live KPIs

---

## Screenshots

Add screenshots to `screenshots/` and update these placeholders:

- `screenshots/executive_summary.png`
- `screenshots/regional_analytics.png`
- `screenshots/product_analytics.png`
- `screenshots/customer_intelligence.png`
- `screenshots/forecasting.png`
- `screenshots/ai_insights.png`

---

## Forecasting approach (Prophet)

- Aggregates **monthly revenue** (`ds`, `y`)
- Fits Prophet with yearly seasonality (and optional holiday effects if added)
- Produces:
  - forecast line
  - confidence bands (`yhat_lower`, `yhat_upper`)
  - decomposition (trend + seasonality)

---

## Production-minded engineering details

- **Idempotent loading**: dimensions are de-duplicated with natural keys
- **Indexes**: common filter columns are indexed (date, region, category)
- **Typed settings**: Pydantic Settings with `.env` support
- **Modular services**: API routes + analytics services separated cleanly
- **Export & reporting**: CSV export endpoints and dashboard downloads
- **Anomaly detection (bonus)**: z-score based month-over-month alerts

---

## Future improvements (roadmap)

- Add role-based access control (RBAC) and SSO integration
- Persist forecast models per segment (region/category) with model registry
- Add a semantic metrics layer (dbt-style) for governed KPIs
- Add automated data quality checks (Great Expectations)
- Add scheduled refresh with Airflow/Dagster

---

## License

MIT (optional) — update as needed.
