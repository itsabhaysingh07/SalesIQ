from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.app.db import get_db
from backend.app.filters import FilterParams
from backend.app.schemas import Insight, InsightsResponse
from backend.app.services.insights_service import insights


router = APIRouter(prefix="/insights", tags=["insights"])


@router.get("", response_model=InsightsResponse)
def get_insights(filters: FilterParams = Depends(), db: Session = Depends(get_db)) -> InsightsResponse:
    items = insights(db, filters)
    return InsightsResponse(
        insights=[Insight(category=i.category, message=i.message, severity=i.severity) for i in items]
    )

