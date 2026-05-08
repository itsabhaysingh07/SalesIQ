from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard import api_client
from dashboard.ui import inject_css, money, page_config, sidebar_filters


def main() -> None:
    page_config()
    inject_css()

    st.markdown("## Customer Intelligence")
    filters = sidebar_filters()

    payload = api_client.get_customers(filters)
    repeat_customers = int(payload.get("repeat_customers", 0) or 0)
    top = pd.DataFrame(payload.get("top_customers", []))

    c1, c2, c3 = st.columns(3)
    c1.metric("Repeat Customers", f"{repeat_customers:,}")
    c2.metric("High-Value Customers (Top 20)", f"{min(len(top), 20):,}")
    c3.metric("Revenue Concentration (Top 10)", "—" if top.empty else f"{(top.head(10)['lifetime_revenue'].sum()/max(top['lifetime_revenue'].sum(),1e-9))*100:.1f}%")

    st.markdown("---")
    if top.empty:
        st.info("No customer data returned for selected filters.")
        return

    top = top.sort_values("lifetime_revenue", ascending=False).head(50)
    top["clv_proxy"] = top["lifetime_revenue"]  # clear naming for business users

    left, right = st.columns(2)
    with left:
        st.markdown("### High-value Customers (CLV Proxy)")
        fig = px.bar(
            top.head(20).sort_values("clv_proxy", ascending=True),
            x="clv_proxy",
            y="customer_name",
            orientation="h",
            labels={"clv_proxy": "Lifetime Revenue (proxy)", "customer_name": "Customer"},
        )
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=520)
        st.plotly_chart(fig, use_container_width=True)

    with right:
        st.markdown("### Revenue vs Profit (Customer)")
        fig = px.scatter(
            top,
            x="lifetime_revenue",
            y="lifetime_profit",
            size="orders",
            hover_name="customer_name",
            labels={"lifetime_revenue": "Revenue", "lifetime_profit": "Profit"},
        )
        fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=520)
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("### Customer Table + Export")
    show = top.copy()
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
    show["Revenue"] = show["Revenue"].map(float)
    show["Profit"] = show["Profit"].map(float)
    show["Margin"] = show["Margin"].map(lambda x: f"{float(x)*100:.1f}%")
    st.dataframe(show[["Customer", "Revenue", "Profit", "Orders", "Margin"]], use_container_width=True, hide_index=True)

    st.download_button(
        "Download Customers (CSV)",
        show.to_csv(index=False).encode("utf-8"),
        "customers.csv",
        "text/csv",
    )

    st.markdown("---")
    best = top.sort_values("lifetime_profit", ascending=False).iloc[0]
    st.markdown(
        f"<div class='siq-card'><div class='siq-title'>Executive note</div>"
        f"<div class='siq-muted'>Top profit customer is <b>{best['customer_name']}</b> with "
        f"<b>{money(best['lifetime_profit'])}</b> profit. Consider a retention playbook and upsell targeting for similar profiles.</div></div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()

