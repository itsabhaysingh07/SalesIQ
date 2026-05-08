from __future__ import annotations

from datetime import date
from typing import Any

from pydantic import BaseModel, Field


class KPIResponse(BaseModel):
    total_revenue: float
    total_profit: float
    total_orders: int
    profit_margin: float
    growth_pct: float | None = None
    forecast_revenue_next_month: float | None = None


class TimeSeriesPoint(BaseModel):
    ds: date
    y: float


class SalesTrendResponse(BaseModel):
    granularity: str = Field(default="month", description="month|day")
    series: list[TimeSeriesPoint]


class BreakdownRow(BaseModel):
    label: str
    revenue: float
    profit: float
    orders: int
    margin: float


class BreakdownResponse(BaseModel):
    dimension: str
    rows: list[BreakdownRow]


class ForecastPoint(BaseModel):
    ds: date
    yhat: float
    yhat_lower: float
    yhat_upper: float


class ForecastResponse(BaseModel):
    granularity: str = "month"
    history: list[TimeSeriesPoint]
    forecast: list[ForecastPoint]
    components: dict[str, Any] | None = None


class Insight(BaseModel):
    category: str
    message: str
    severity: str = Field(default="info", description="info|watch|risk|opportunity")


class InsightsResponse(BaseModel):
    insights: list[Insight]

