from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from sqlalchemy import Select, and_, case, desc, distinct, func, select
from sqlalchemy.orm import Session

from backend.app.filters import FilterParams
from backend.app.models import DimCustomer, DimDate, DimGeo, DimProduct, DimSegment, FactOrder
from backend.app.services.query_helpers import apply_fact_filters, base_fact_join_stmt


@dataclass(frozen=True)
class KPIResult:
    total_revenue: float
    total_profit: float
    total_orders: int
    profit_margin: float
    growth_pct: float | None


def _safe_float(v) -> float:
    return float(v or 0)


def kpis(db: Session, f: FilterParams) -> KPIResult:
    join = base_fact_join_stmt()

    stmt = (
        select(
            func.sum(FactOrder.sales).label("revenue"),
            func.sum(FactOrder.profit).label("profit"),
            func.count(distinct(FactOrder.order_id)).label("orders"),
        )
        .select_from(join)
    )
    stmt = apply_fact_filters(stmt, f)
    row = db.execute(stmt).mappings().one()

    revenue = _safe_float(row["revenue"])
    profit = _safe_float(row["profit"])
    orders = int(row["orders"] or 0)
    margin = (profit / revenue) if revenue else 0.0

    # Growth% = last full month revenue vs prior month revenue (within filtered set if dates provided)
    growth = _calc_mom_growth_pct(db, f)

    return KPIResult(
        total_revenue=revenue,
        total_profit=profit,
        total_orders=orders,
        profit_margin=margin,
        growth_pct=growth,
    )


def _calc_mom_growth_pct(db: Session, f: FilterParams) -> float | None:
    join = base_fact_join_stmt()
    stmt = (
        select(
            DimDate.month_start.label("month_start"),
            func.sum(FactOrder.sales).label("revenue"),
        )
        .select_from(join)
        .group_by(DimDate.month_start)
        .order_by(desc(DimDate.month_start))
        .limit(2)
    )
    stmt = apply_fact_filters(stmt, f)
    rows = list(db.execute(stmt).mappings().all())
    if len(rows) < 2:
        return None
    current = _safe_float(rows[0]["revenue"])
    prev = _safe_float(rows[1]["revenue"])
    if prev == 0:
        return None
    return (current - prev) / prev


def monthly_sales_series(db: Session, f: FilterParams) -> list[tuple[date, float]]:
    join = base_fact_join_stmt()
    stmt = (
        select(
            DimDate.month_start.label("ds"),
            func.sum(FactOrder.sales).label("y"),
        )
        .select_from(join)
        .group_by(DimDate.month_start)
        .order_by(DimDate.month_start)
    )
    stmt = apply_fact_filters(stmt, f)
    rows = db.execute(stmt).mappings().all()
    return [(r["ds"], _safe_float(r["y"])) for r in rows]


def breakdown(
    db: Session,
    f: FilterParams,
    dimension: str,
    limit: int = 15,
) -> list[dict]:
    join = base_fact_join_stmt()

    dim_col = {
        "region": DimGeo.region,
        "state": DimGeo.state,
        "category": DimProduct.category,
        "sub_category": DimProduct.sub_category,
        "segment": DimSegment.segment,
        "customer": DimCustomer.customer_name,
        "product": DimProduct.product_name,
    }.get(dimension)

    if dim_col is None:
        raise ValueError(f"Unsupported dimension: {dimension}")

    stmt = (
        select(
            dim_col.label("label"),
            func.sum(FactOrder.sales).label("revenue"),
            func.sum(FactOrder.profit).label("profit"),
            func.count(distinct(FactOrder.order_id)).label("orders"),
        )
        .select_from(join)
        .group_by(dim_col)
        .order_by(desc(func.sum(FactOrder.sales)))
        .limit(limit)
    )
    stmt = apply_fact_filters(stmt, f)
    rows = db.execute(stmt).mappings().all()

    out: list[dict] = []
    for r in rows:
        revenue = _safe_float(r["revenue"])
        profit = _safe_float(r["profit"])
        out.append(
            {
                "label": r["label"] if r["label"] is not None else "Unknown",
                "revenue": revenue,
                "profit": profit,
                "orders": int(r["orders"] or 0),
                "margin": (profit / revenue) if revenue else 0.0,
            }
        )
    return out

