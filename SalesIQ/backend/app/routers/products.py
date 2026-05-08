from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, distinct, func, select
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.filters import FilterParams
from backend.app.models import DimProduct, FactOrder
from backend.app.schemas import BreakdownResponse
from backend.app.services.metrics_service import breakdown
from backend.app.services.query_helpers import apply_fact_filters, base_fact_join_stmt


router = APIRouter(prefix="/products", tags=["products"])


@router.get("", response_model=dict)
def product_overview(filters: FilterParams = Depends(), db: Session = Depends(get_db)) -> dict:
    join = base_fact_join_stmt()

    # Category trends (top categories)
    by_category = breakdown(db, filters, dimension="category", limit=20)

    # Top products by revenue and profit (separate queries for clarity)
    stmt = (
        select(
            DimProduct.product_name.label("product_name"),
            DimProduct.category.label("category"),
            DimProduct.sub_category.label("sub_category"),
            func.sum(FactOrder.sales).label("revenue"),
            func.sum(FactOrder.profit).label("profit"),
            func.count(distinct(FactOrder.order_id)).label("orders"),
        )
        .select_from(join)
        .group_by(DimProduct.product_name, DimProduct.category, DimProduct.sub_category)
    )
    stmt = apply_fact_filters(stmt, filters)

    top_revenue = db.execute(stmt.order_by(desc(func.sum(FactOrder.sales))).limit(15)).mappings().all()
    top_profit = db.execute(stmt.order_by(desc(func.sum(FactOrder.profit))).limit(15)).mappings().all()
    worst_profit = db.execute(stmt.order_by(func.sum(FactOrder.profit)).limit(15)).mappings().all()

    def norm(rows):
        out = []
        for r in rows:
            revenue = float(r["revenue"] or 0)
            profit = float(r["profit"] or 0)
            out.append(
                {
                    "product_name": r["product_name"],
                    "category": r["category"],
                    "sub_category": r["sub_category"],
                    "revenue": revenue,
                    "profit": profit,
                    "orders": int(r["orders"] or 0),
                    "margin": (profit / revenue) if revenue else 0.0,
                }
            )
        return out

    return {
        "category_summary": by_category,
        "top_products_by_revenue": norm(top_revenue),
        "top_products_by_profit": norm(top_profit),
        "worst_products_by_profit": norm(worst_profit),
    }

