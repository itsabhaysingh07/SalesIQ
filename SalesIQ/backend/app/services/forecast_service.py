from __future__ import annotations

from datetime import date

from sqlalchemy.orm import Session

from backend.app.filters import FilterParams
from backend.app.services.metrics_service import monthly_sales_series
from forecasting.prophet_forecaster import ProphetForecaster


def build_monthly_history(db: Session, f: FilterParams) -> list[tuple[date, float]]:
    return monthly_sales_series(db, f)


def forecast_monthly(db: Session, f: FilterParams, periods: int = 12):
    history = build_monthly_history(db, f)
    forecaster = ProphetForecaster()
    return forecaster.fit_predict(history, periods=periods)


def forecast_next_month_revenue(db: Session, f: FilterParams) -> float | None:
    history = build_monthly_history(db, f)
    if len(history) < 6:
        return None
    forecaster = ProphetForecaster()
    result = forecaster.fit_predict(history, periods=1)
    if not result["forecast"]:
        return None
    return float(result["forecast"][-1]["yhat"])

