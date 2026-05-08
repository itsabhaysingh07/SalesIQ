from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any

import requests
import streamlit as st


@dataclass(frozen=True)
class APIConfig:
    base_url: str


@st.cache_resource
def api_config() -> APIConfig:
    base = st.secrets.get("API_BASE_URL", None) if hasattr(st, "secrets") else None
    base = base or st.session_state.get("API_BASE_URL") or "http://127.0.0.1:8000"
    return APIConfig(base_url=base.rstrip("/"))


def _filters_to_params(filters: dict[str, Any]) -> dict[str, Any]:
    params: dict[str, Any] = {}
    for k, v in filters.items():
        if v is None:
            continue
        if isinstance(v, (list, tuple)):
            if v:
                params[k] = ",".join([str(x) for x in v])
        elif isinstance(v, date):
            params[k] = v.isoformat()
        else:
            params[k] = v
    return params


@st.cache_data(ttl=60)
def api_get(path: str, params: dict[str, Any] | None = None) -> Any:
    cfg = api_config()
    url = f"{cfg.base_url}{path}"
    r = requests.get(url, params=params or {}, timeout=20)
    r.raise_for_status()
    return r.json()


def get_kpis(filters: dict[str, Any]) -> dict:
    return api_get("/kpis", _filters_to_params(filters))


def get_sales_trend(filters: dict[str, Any]) -> dict:
    return api_get("/sales/trend", _filters_to_params(filters))


def get_breakdown(dimension: str, filters: dict[str, Any], limit: int = 15) -> dict:
    params = {"dimension": dimension, "limit": limit}
    params.update(_filters_to_params(filters))
    return api_get("/sales/breakdown", params)


def get_products(filters: dict[str, Any]) -> dict:
    return api_get("/products", _filters_to_params(filters))


def get_customers(filters: dict[str, Any]) -> dict:
    return api_get("/customers", _filters_to_params(filters))


def get_forecast(filters: dict[str, Any], periods: int = 12) -> dict:
    params = {"periods": periods, "include_components": True}
    params.update(_filters_to_params(filters))
    return api_get("/forecast", params)


def get_insights(filters: dict[str, Any]) -> dict:
    return api_get("/insights", _filters_to_params(filters))

