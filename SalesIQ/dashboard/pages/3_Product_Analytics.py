from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard import api_client
from dashboard.ui import inject_css, money, page_config, sidebar_filters


def main() -> None:
    page_config()
    inject_css()

    st.markdown("## Product Analytics")
    filters = sidebar_filters()

    payload = api_client.get_products(filters)
    cat = pd.DataFrame(payload.get("category_summary", []))
    top_rev = pd.DataFrame(payload.get("top_products_by_revenue", []))
    top_profit = pd.DataFrame(payload.get("top_products_by_profit", []))
    worst_profit = pd.DataFrame(payload.get("worst_products_by_profit", []))

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Category Performance")
        if cat.empty:
            st.info("No category data returned for selected filters.")
        else:
            fig = px.bar(
                cat.sort_values("revenue", ascending=True),
                x="revenue",
                y="label",
                orientation="h",
                color="margin",
                color_continuous_scale=["#C0392B", "#F4D03F", "#27AE60"],
                labels={"label": "Category", "revenue": "Revenue", "margin": "Margin"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=420)
            fig.update_coloraxes(colorbar_tickformat=".0%")
            st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.markdown("### Revenue vs Profit (Category)")
        if not cat.empty:
            fig = px.scatter(
                cat,
                x="revenue",
                y="profit",
                size="orders",
                color="label",
                hover_data=["margin"],
                labels={"label": "Category", "revenue": "Revenue", "profit": "Profit"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=420)
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    t1, t2, t3 = st.tabs(["Top by Revenue", "Top by Profit", "Worst by Profit"])

    with t1:
        st.markdown("### Best-selling Products")
        if top_rev.empty:
            st.info("No product data returned for selected filters.")
        else:
            top_rev2 = top_rev.copy()
            fig = px.bar(
                top_rev2.sort_values("revenue", ascending=True).tail(15),
                x="revenue",
                y="product_name",
                orientation="h",
                color="category",
                labels={"revenue": "Revenue", "product_name": "Product"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=520)
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(top_rev2, use_container_width=True, hide_index=True)
            st.download_button(
                "Download Top Products by Revenue (CSV)",
                top_rev2.to_csv(index=False).encode("utf-8"),
                "top_products_revenue.csv",
                "text/csv",
            )

    with t2:
        st.markdown("### Most Profitable Products")
        if top_profit.empty:
            st.info("No product data returned for selected filters.")
        else:
            top_profit2 = top_profit.copy()
            fig = px.bar(
                top_profit2.sort_values("profit", ascending=True).tail(15),
                x="profit",
                y="product_name",
                orientation="h",
                color="category",
                labels={"profit": "Profit", "product_name": "Product"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=520)
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(top_profit2, use_container_width=True, hide_index=True)

    with t3:
        st.markdown("### Loss-makers (Priority Fix List)")
        if worst_profit.empty:
            st.info("No product data returned for selected filters.")
        else:
            worst = worst_profit.copy()
            fig = px.bar(
                worst.sort_values("profit", ascending=True).head(15),
                x="profit",
                y="product_name",
                orientation="h",
                color="category",
                labels={"profit": "Profit", "product_name": "Product"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=520)
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(worst, use_container_width=True, hide_index=True)

    st.markdown("---")
    if not top_rev.empty:
        st.markdown("### Quick Insight")
        best = top_rev.sort_values("revenue", ascending=False).iloc[0]
        st.markdown(
            f"<div class='siq-card'><div class='siq-title'>Revenue driver</div>"
            f"<div class='siq-muted'><b>{best['product_name']}</b> is the top revenue product at "
            f"<b>{money(best['revenue'])}</b>. Consider optimizing availability and pricing to protect volume.</div></div>",
            unsafe_allow_html=True,
        )


if __name__ == "__main__":
    main()

