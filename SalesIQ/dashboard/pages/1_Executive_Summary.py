from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from dashboard import api_client
from dashboard.ui import inject_css, money, page_config, pct, sidebar_filters


def _series_df(series: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(series)
    if not df.empty:
        df["ds"] = pd.to_datetime(df["ds"])
        df = df.sort_values("ds")
    return df


def main() -> None:
    page_config()
    inject_css()

    st.markdown("## Executive Summary")
    filters = sidebar_filters()

    k = api_client.get_kpis(filters)
    trend = api_client.get_sales_trend(filters)
    by_category = api_client.get_breakdown("category", filters, limit=12)
    by_region = api_client.get_breakdown("region", filters, limit=12)
    customers = api_client.get_customers(filters)

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Revenue", money(k["total_revenue"]))
    c2.metric("Total Profit", money(k["total_profit"]))
    c3.metric("Total Orders", f"{k['total_orders']:,}")
    c4.metric("Profit Margin", pct(k["profit_margin"]))
    c5.metric("Growth (MoM)", pct(k.get("growth_pct")))
    c6.metric("Forecast (Next Month)", money(k.get("forecast_revenue_next_month") or 0.0))

    st.markdown("---")

    left, right = st.columns([2, 1])
    with left:
        st.markdown("### Revenue Trend (Monthly)")
        df = _series_df(trend["series"])
        if df.empty:
            st.info("No data returned for the selected filters.")
        else:
            fig = px.area(df, x="ds", y="y", labels={"ds": "Month", "y": "Revenue"})
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=360)
            st.plotly_chart(fig, use_container_width=True)

    with right:
        st.markdown("### Profitability Snapshot")
        margin = float(k["profit_margin"] or 0)
        fig = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=margin * 100,
                number={"suffix": "%", "font": {"size": 36}},
                gauge={
                    "axis": {"range": [0, 50]},
                    "bar": {"color": "#1F4E79"},
                    "steps": [
                        {"range": [0, 10], "color": "#FDE2E2"},
                        {"range": [10, 25], "color": "#FFF1C9"},
                        {"range": [25, 50], "color": "#DFF5E1"},
                    ],
                },
            )
        )
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=360)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Mix & Drivers")
    cA, cB = st.columns(2)
    with cA:
        df_cat = pd.DataFrame(by_category["rows"])
        if not df_cat.empty:
            fig = px.bar(
                df_cat.sort_values("revenue", ascending=True),
                x="revenue",
                y="label",
                orientation="h",
                title="Revenue by Category",
                labels={"label": "Category", "revenue": "Revenue"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=35, b=10), height=420)
            st.plotly_chart(fig, use_container_width=True)

    with cB:
        df_reg = pd.DataFrame(by_region["rows"])
        if not df_reg.empty:
            fig = px.bar(
                df_reg.sort_values("revenue", ascending=True),
                x="revenue",
                y="label",
                orientation="h",
                title="Revenue by Region",
                labels={"label": "Region", "revenue": "Revenue"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=35, b=10), height=420)
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Top Customers (Value Concentration)")
    top = pd.DataFrame(customers.get("top_customers", []))
    if top.empty:
        st.info("No customers returned for selected filters.")
    else:
        top = top.sort_values("lifetime_revenue", ascending=False).head(20)
        top["cum_share"] = top["lifetime_revenue"].cumsum() / max(top["lifetime_revenue"].sum(), 1e-9)

        fig = px.line(
            top.reset_index(drop=True),
            x=top.reset_index(drop=True).index + 1,
            y="cum_share",
            markers=True,
            title="Pareto Curve — Cumulative Revenue Share (Top Customers)",
            labels={"x": "Customer Rank", "cum_share": "Cumulative Share"},
        )
        fig.update_yaxes(tickformat=".0%")
        fig.update_layout(margin=dict(l=10, r=10, t=35, b=10), height=320)
        st.plotly_chart(fig, use_container_width=True)

        show = top[
            ["customer_name", "lifetime_revenue", "lifetime_profit", "orders", "margin"]
        ].copy()
        show.rename(
            columns={
                "customer_name": "Customer",
                "lifetime_revenue": "Revenue",
                "lifetime_profit": "Profit",
                "orders": "Orders",
                "margin": "Margin",
            },
            inplace=True,
        )
        show["Revenue"] = show["Revenue"].map(lambda x: float(x))
        show["Profit"] = show["Profit"].map(lambda x: float(x))
        show["Margin"] = show["Margin"].map(lambda x: f"{float(x)*100:.1f}%")

        st.dataframe(show, use_container_width=True, hide_index=True)

        csv = top.to_csv(index=False).encode("utf-8")
        st.download_button("Download Top Customers (CSV)", csv, "top_customers.csv", "text/csv")


if __name__ == "__main__":
    main()

