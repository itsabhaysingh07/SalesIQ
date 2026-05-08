from __future__ import annotations

import pandas as pd
import streamlit as st

from dashboard import api_client
from dashboard.ui import inject_css, page_config, sidebar_filters


def _badge(severity: str) -> str:
    severity = (severity or "info").lower()
    if severity == "risk":
        return "<span style='background:#FDE2E2;color:#8E1B1B;padding:2px 8px;border-radius:999px;font-weight:600;'>Risk</span>"
    if severity == "opportunity":
        return "<span style='background:#DFF5E1;color:#145A32;padding:2px 8px;border-radius:999px;font-weight:600;'>Opportunity</span>"
    if severity == "watch":
        return "<span style='background:#FFF1C9;color:#7D6608;padding:2px 8px;border-radius:999px;font-weight:600;'>Watch</span>"
    return "<span style='background:#EAEFF6;color:#1F4E79;padding:2px 8px;border-radius:999px;font-weight:600;'>Info</span>"


def main() -> None:
    page_config()
    inject_css()

    st.markdown("## AI Business Insights")
    st.markdown(
        "<div class='siq-muted'>Consulting-style narrative insights generated from live KPIs and mix analytics.</div>",
        unsafe_allow_html=True,
    )

    filters = sidebar_filters()
    payload = api_client.get_insights(filters)
    items = payload.get("insights", [])

    if not items:
        st.info("No insights available for the selected filters.")
        return

    for it in items:
        st.markdown(
            f"<div class='siq-card' style='margin-bottom:12px;'>"
            f"<div class='siq-title'>{it.get('category','Insight')} &nbsp; {_badge(it.get('severity','info'))}</div>"
            f"<div class='siq-muted'>{it.get('message','')}</div>"
            f"</div>",
            unsafe_allow_html=True,
        )

    df = pd.DataFrame(items)
    st.download_button(
        "Download Insights (CSV)",
        df.to_csv(index=False).encode("utf-8"),
        "insights.csv",
        "text/csv",
    )


if __name__ == "__main__":
    main()

