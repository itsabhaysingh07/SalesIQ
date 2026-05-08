from __future__ import annotations

import streamlit as st

from dashboard.ui import inject_css, page_config


def main() -> None:
    page_config()
    inject_css()

    st.markdown("## SalesIQ – Intelligent Sales Analytics & Forecasting")
    st.markdown(
        "<div class='siq-muted'>Use the pages in the left sidebar to explore executive KPIs, regional/product/customer analytics, forecasting, and AI insights.</div>",
        unsafe_allow_html=True,
    )

    st.markdown("---")
    st.markdown(
        """
<div class="siq-card">
  <div class="siq-title">Quick start</div>
  <div class="siq-muted">
    1) Load the dataset into MySQL: <code>python main.py load</code><br/>
    2) Start the API: <code>python main.py api</code><br/>
    3) Open dashboards via: <code>python main.py dashboard</code>
  </div>
</div>
        """,
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()

