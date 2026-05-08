from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.filters import FilterParams
from backend.app.schemas import KPIResponse
from backend.app.services.metrics_service import kpis
from backend.app.services.forecast_service import forecast_next_month_revenue


router = APIRouter(prefix="/kpis", tags=["kpis"])


@router.get("", response_model=KPIResponse)
def get_kpis(filters: FilterParams = Depends(), db: Session = Depends(get_db)) -> KPIResponse:
    res = kpis(db, filters)
    next_month = forecast_next_month_revenue(db, filters)
    return KPIResponse(
        total_revenue=res.total_revenue,
        total_profit=res.total_profit,
        total_orders=res.total_orders,
        profit_margin=res.profit_margin,
        growth_pct=res.growth_pct,
        forecast_revenue_next_month=next_month,
    )

