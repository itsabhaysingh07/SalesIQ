from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.filters import FilterParams
from backend.app.schemas import ForecastPoint, ForecastResponse, TimeSeriesPoint
from backend.app.services.forecast_service import forecast_monthly


router = APIRouter(prefix="/forecast", tags=["forecast"])


@router.get("", response_model=ForecastResponse)
def get_forecast(
    periods: int = Query(12, ge=1, le=36, description="Number of future months to predict"),
    include_components: bool = Query(True),
    filters: FilterParams = Depends(),
    db: Session = Depends(get_db),
) -> ForecastResponse:
    result = forecast_monthly(db, filters, periods=periods)

    history = [TimeSeriesPoint(ds=p["ds"], y=float(p["y"])) for p in result["history"]]
    forecast = [
        ForecastPoint(
            ds=p["ds"],
            yhat=float(p["yhat"]),
            yhat_lower=float(p["yhat_lower"]),
            yhat_upper=float(p["yhat_upper"]),
        )
        for p in result["forecast"]
    ]
    return ForecastResponse(
        granularity="month",
        history=history,
        forecast=forecast,
        components=result["components"] if include_components else None,
    )

