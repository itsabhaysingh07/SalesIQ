from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import desc, distinct, func, select
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.filters import FilterParams
from backend.app.models import DimCustomer, DimDate, FactOrder
from backend.app.services.query_helpers import apply_fact_filters, base_fact_join_stmt


router = APIRouter(prefix="/customers", tags=["customers"])


@router.get("", response_model=dict)
def customer_intelligence(filters: FilterParams = Depends(), db: Session = Depends(get_db)) -> dict:
    join = base_fact_join_stmt()

    # Customer lifetime approximation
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
    stmt = apply_fact_filters(stmt, filters)

    top_customers = db.execute(stmt.order_by(desc(func.sum(FactOrder.sales))).limit(20)).mappings().all()

    # Repeat customers
    rpt_stmt = (
        select(FactOrder.customer_id)
        .select_from(join)
        .group_by(FactOrder.customer_id)
        .having(func.count(distinct(FactOrder.order_id)) >= 2)
    )
    rpt_stmt = apply_fact_filters(rpt_stmt, filters)
    repeat_count = len(db.execute(rpt_stmt).all())

    def norm(rows):
        out = []
        for r in rows:
            rev = float(r["lifetime_revenue"] or 0)
            prof = float(r["lifetime_profit"] or 0)
            out.append(
                {
                    "customer_name": r["customer_name"],
                    "lifetime_revenue": rev,
                    "lifetime_profit": prof,
                    "orders": int(r["orders"] or 0),
                    "first_order_date": r["first_order_date"].isoformat() if r["first_order_date"] else None,
                    "last_order_date": r["last_order_date"].isoformat() if r["last_order_date"] else None,
                    "margin": (prof / rev) if rev else 0.0,
                }
            )
        return out

    return {
        "repeat_customers": repeat_count,
        "top_customers": norm(top_customers),
    }

