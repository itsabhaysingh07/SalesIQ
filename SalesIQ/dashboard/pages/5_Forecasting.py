from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard import api_client
from dashboard.ui import inject_css, money, page_config, sidebar_filters


def main() -> None:
    page_config()
    inject_css()

    st.markdown("## Forecasting (Prophet)")
    filters = sidebar_filters()

    periods = st.sidebar.slider("Forecast horizon (months)", min_value=3, max_value=24, value=12, step=1)

    payload = api_client.get_forecast(filters, periods=periods)
    hist = pd.DataFrame(payload.get("history", []))
    fcst = pd.DataFrame(payload.get("forecast", []))

    if hist.empty:
        st.info("Not enough data for forecasting with the current filters.")
        return

    hist["ds"] = pd.to_datetime(hist["ds"])
    hist = hist.sort_values("ds")
    if not fcst.empty:
        fcst["ds"] = pd.to_datetime(fcst["ds"])
        fcst = fcst.sort_values("ds")

    st.markdown("### Monthly Revenue Forecast")

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist["ds"], y=hist["y"], name="Actual", mode="lines+markers", line=dict(color="#1F4E79")))

    if not fcst.empty:
        fig.add_trace(go.Scatter(x=fcst["ds"], y=fcst["yhat"], name="Forecast", mode="lines", line=dict(color="#2E86C1", dash="dash")))
        fig.add_trace(
            go.Scatter(
                x=pd.concat([fcst["ds"], fcst["ds"][::-1]]),
                y=pd.concat([fcst["yhat_upper"], fcst["yhat_lower"][::-1]]),
                fill="toself",
                fillcolor="rgba(46,134,193,0.15)",
                line=dict(color="rgba(255,255,255,0)"),
                hoverinfo="skip",
                showlegend=True,
                name="Confidence (90%)",
            )
        )

        headline = float(fcst["yhat"].iloc[-1])
        st.caption(f"Projected revenue at horizon: **{money(headline)}**")

    fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=420, yaxis_title="Revenue", xaxis_title="Month")
    st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    st.markdown("### Decomposition (Trend / Seasonality)")
    comps = payload.get("components") or {}
    trend = pd.DataFrame(comps.get("trend", []))
    yearly = pd.DataFrame(comps.get("yearly", []))

    c1, c2 = st.columns(2)
    with c1:
        if not trend.empty:
            trend["ds"] = pd.to_datetime(trend["ds"])
            fig2 = go.Figure(go.Scatter(x=trend["ds"], y=trend["value"], mode="lines", name="Trend", line=dict(color="#1F4E79")))
            fig2.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=320, yaxis_title="Trend")
            st.plotly_chart(fig2, use_container_width=True)
        else:
            st.info("Trend component not available for the current series.")

    with c2:
        if not yearly.empty:
            yearly["ds"] = pd.to_datetime(yearly["ds"])
            fig3 = go.Figure(go.Scatter(x=yearly["ds"], y=yearly["value"], mode="lines", name="Yearly", line=dict(color="#2E86C1")))
            fig3.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=320, yaxis_title="Yearly Seasonality")
            st.plotly_chart(fig3, use_container_width=True)
        else:
            st.info("Seasonality component not available for the current series.")

    st.markdown("### Export Forecast")
    if not fcst.empty:
        st.download_button(
            "Download Forecast (CSV)",
            fcst.to_csv(index=False).encode("utf-8"),
            "forecast.csv",
            "text/csv",
        )


if __name__ == "__main__":
    main()

