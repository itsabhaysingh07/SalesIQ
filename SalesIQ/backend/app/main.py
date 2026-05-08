from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.config import settings
from backend.app.routers.customers import router as customers_router
from backend.app.routers.forecast import router as forecast_router
from backend.app.routers.insights import router as insights_router
from backend.app.routers.kpis import router as kpis_router
from backend.app.routers.products import router as products_router
from backend.app.routers.sales import router as sales_router


def _parse_origins(v: str) -> list[str]:
    v = (v or "").strip()
    if not v or v == "*":
        return ["*"]
    return [x.strip() for x in v.split(",") if x.strip()]


app = FastAPI(
    title="SalesIQ API",
    version="1.0.0",
    description="Enterprise sales analytics and forecasting API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_parse_origins(settings.cors_allow_origins),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(kpis_router)
app.include_router(sales_router)
app.include_router(products_router)
app.include_router(customers_router)
app.include_router(forecast_router)
app.include_router(insights_router)


@app.get("/health", tags=["ops"])
def health() -> dict:
    return {"status": "ok"}

