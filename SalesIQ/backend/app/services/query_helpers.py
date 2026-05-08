from __future__ import annotations

from datetime import date

from sqlalchemy import Select, and_
from sqlalchemy.sql import ColumnElement

from backend.app.filters import FilterParams
from backend.app.models import DimCustomer, DimDate, DimGeo, DimProduct, DimSegment, DimShipMode, FactOrder


def _in_condition(col: ColumnElement, values: list[str] | None) -> ColumnElement | None:
    if not values:
        return None
    return col.in_(values)


def apply_fact_filters(stmt: Select, f: FilterParams) -> Select:
    """
    Apply consistent filters across endpoints.
    Filters are applied against dimension attributes where appropriate.
    """
    conditions: list[ColumnElement] = []

    if f.start_date:
        conditions.append(DimDate.dt >= f.start_date)
    if f.end_date:
        conditions.append(DimDate.dt <= f.end_date)

    for cond in [
        _in_condition(DimGeo.region, f.region),
        _in_condition(DimGeo.state, f.state),
        _in_condition(DimProduct.category, f.category),
        _in_condition(DimProduct.sub_category, f.sub_category),
        _in_condition(DimSegment.segment, f.segment),
        _in_condition(DimShipMode.ship_mode, f.ship_mode),
        _in_condition(DimCustomer.customer_name, f.customer),
        _in_condition(DimProduct.product_name, f.product),
    ]:
        if cond is not None:
            conditions.append(cond)

    if conditions:
        stmt = stmt.where(and_(*conditions))
    return stmt


def base_fact_join_stmt():
    """
    Standard join path so filters and aggregations are consistent.
    """
    return (
        FactOrder.__table__
        .join(DimDate.__table__, DimDate.date_id == FactOrder.order_date_id)
        .join(DimGeo.__table__, DimGeo.geo_id == FactOrder.geo_id)
        .join(DimProduct.__table__, DimProduct.product_id == FactOrder.product_id)
        .join(DimCustomer.__table__, DimCustomer.customer_id == FactOrder.customer_id)
        .outerjoin(DimSegment.__table__, DimSegment.segment_id == FactOrder.segment_id)
        .outerjoin(DimShipMode.__table__, DimShipMode.ship_mode_id == FactOrder.ship_mode_id)
    )

