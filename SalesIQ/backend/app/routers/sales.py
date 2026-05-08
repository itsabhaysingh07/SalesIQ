from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.filters import FilterParams
from backend.app.schemas import BreakdownResponse, SalesTrendResponse, TimeSeriesPoint
from backend.app.services.metrics_service import breakdown, monthly_sales_series


router = APIRouter(prefix="/sales", tags=["sales"])


@router.get("/trend", response_model=SalesTrendResponse)
def sales_trend(filters: FilterParams = Depends(), db: Session = Depends(get_db)) -> SalesTrendResponse:
    series = monthly_sales_series(db, filters)
    return SalesTrendResponse(
        granularity="month",
        series=[TimeSeriesPoint(ds=ds, y=float(y)) for ds, y in series],
    )


@router.get("/breakdown", response_model=BreakdownResponse)
def sales_breakdown(
    dimension: str = Query(..., description="region|state|category|sub_category|segment|customer|product"),
    limit: int = Query(15, ge=1, le=200),
    filters: FilterParams = Depends(),
    db: Session = Depends(get_db),
) -> BreakdownResponse:
    rows = breakdown(db, filters, dimension=dimension, limit=limit)
    return BreakdownResponse(dimension=dimension, rows=rows)

