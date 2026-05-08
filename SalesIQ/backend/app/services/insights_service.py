from __future__ import annotations

from sqlalchemy import desc, distinct, func, select
from sqlalchemy.orm import Session

from analytics.insights_engine import InsightItem, generate_insights
from backend.app.filters import FilterParams
from backend.app.models import DimCustomer, DimDate, FactOrder
from backend.app.services.metrics_service import breakdown, kpis, monthly_sales_series
from backend.app.services.query_helpers import apply_fact_filters, base_fact_join_stmt


def _top_customers(db: Session, f: FilterParams, limit: int = 20) -> list[dict]:
    join = base_fact_join_stmt()
    stmt = (
        select(
            DimCustomer.customer_name.label("customer_name"),
            func.sum(FactOrder.sales).label("lifetime_revenue"),
            func.sum(FactOrder.profit).label("lifetime_profit"),
            func.count(distinct(FactOrder.order_id)).label("orders"),
            func.min(DimDate.dt).label("first_order_date"),
            func.max(DimDate.dt).label("last_order_date"),
        )
        .select_from(join)
        .group_by(DimCustomer.customer_name)
    )
    stmt = apply_fact_filters(stmt, f)
    rows = db.execute(stmt.order_by(desc(func.sum(FactOrder.sales))).limit(limit)).mappings().all()
    out = []
    for r in rows:
        out.append(
            {
                "customer_name": r["customer_name"],
                "lifetime_revenue": float(r["lifetime_revenue"] or 0),
                "lifetime_profit": float(r["lifetime_profit"] or 0),
                "orders": int(r["orders"] or 0),
            }
        )
    return out


def insights(db: Session, f: FilterParams) -> list[InsightItem]:
    k = kpis(db, f)
    monthly = monthly_sales_series(db, f)
    category = breakdown(db, f, dimension="category", limit=10)
    region = breakdown(db, f, dimension="region", limit=10)
    customers = _top_customers(db, f, limit=20)

    return generate_insights(
        monthly_series=monthly,
        total_revenue=k.total_revenue,
        total_profit=k.total_profit,
        category_mix=category,
        region_mix=region,
        top_customers=customers,
    )

