from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import streamlit as st


@dataclass(frozen=True)
class Filters:
    start_date: date | None
    end_date: date | None
    region: list[str] | None
    state: list[str] | None
    category: list[str] | None
    sub_category: list[str] | None
    segment: list[str] | None


def page_config() -> None:
    st.set_page_config(
        page_title="SalesIQ",
        page_icon="📈",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def inject_css() -> None:
    st.markdown(
        """
<style>
  .block-container { padding-top: 1.0rem; padding-bottom: 2.0rem; }
  div[data-testid="stMetric"] { background: #FFFFFF; border: 1px solid #E6E8EB; padding: 14px 14px 6px 14px; border-radius: 12px; }
  .siq-card { background: #FFFFFF; border: 1px solid #E6E8EB; padding: 14px; border-radius: 12px; }
  .siq-muted { color: #5A6472; font-size: 0.95rem; }
  .siq-title { font-weight: 700; font-size: 1.15rem; margin-bottom: 0.25rem; }
</style>
        """,
        unsafe_allow_html=True,
    )


def sidebar_filters() -> dict:
    st.sidebar.markdown("### Filters")
    start_date = st.sidebar.date_input("Start date", value=None)
    end_date = st.sidebar.date_input("End date", value=None)

    region = st.sidebar.text_input("Region(s) (comma-separated)", value="")
    state = st.sidebar.text_input("State(s) (comma-separated)", value="")
    category = st.sidebar.text_input("Category(s) (comma-separated)", value="")
    sub_category = st.sidebar.text_input("Sub-Category(s) (comma-separated)", value="")
    segment = st.sidebar.text_input("Segment(s) (comma-separated)", value="")

    def split(v: str) -> list[str] | None:
        v = (v or "").strip()
        if not v:
            return None
        parts = [x.strip() for x in v.split(",") if x.strip()]
        return parts or None

    return {
        "start_date": start_date,
        "end_date": end_date,
        "region": split(region),
        "state": split(state),
        "category": split(category),
        "sub_category": split(sub_category),
        "segment": split(segment),
    }


def money(v: float) -> str:
    v = float(v or 0)
    if abs(v) >= 1_000_000:
        return f"${v/1_000_000:.2f}M"
    if abs(v) >= 1_000:
        return f"${v/1_000:.2f}K"
    return f"${v:.2f}"


def pct(v: float | None) -> str:
    if v is None:
        return "—"
    return f"{float(v)*100:.1f}%"

