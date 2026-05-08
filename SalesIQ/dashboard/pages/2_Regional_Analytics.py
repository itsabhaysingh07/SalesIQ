from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard import api_client
from dashboard.ui import inject_css, page_config, sidebar_filters


def main() -> None:
    page_config()
    inject_css()

    st.markdown("## Regional Analytics")
    filters = sidebar_filters()

    by_region = api_client.get_breakdown("region", filters, limit=30)
    by_state = api_client.get_breakdown("state", filters, limit=60)
    # Regional page focuses on region/state. City-level geo can be added later if needed.

    df_reg = pd.DataFrame(by_region["rows"])
    df_state = pd.DataFrame(by_state["rows"])

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### Region Performance")
        if df_reg.empty:
            st.info("No region data returned for selected filters.")
        else:
            fig = px.bar(
                df_reg.sort_values("revenue", ascending=True),
                x="revenue",
                y="label",
                orientation="h",
                color="margin",
                color_continuous_scale=["#C0392B", "#F4D03F", "#27AE60"],
                labels={"label": "Region", "revenue": "Revenue", "margin": "Margin"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=460)
            fig.update_coloraxes(colorbar_tickformat=".0%")
            st.plotly_chart(fig, use_container_width=True)

    with c2:
        st.markdown("### State Heatmap (Top States)")
        if df_state.empty:
            st.info("No state data returned for selected filters.")
        else:
            df_state2 = df_state.copy()
            df_state2["margin_pct"] = df_state2["margin"] * 100
            fig = px.treemap(
                df_state2,
                path=["label"],
                values="revenue",
                color="margin_pct",
                color_continuous_scale=["#C0392B", "#F4D03F", "#27AE60"],
                labels={"label": "State", "revenue": "Revenue"},
            )
            fig.update_layout(margin=dict(l=10, r=10, t=10, b=10), height=460)
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("### State Detail Table")
    if not df_state.empty:
        show = df_state.copy()
        show.rename(columns={"label": "State"}, inplace=True)
        show["margin"] = show["margin"].map(lambda x: f"{float(x)*100:.1f}%")
        st.dataframe(show, use_container_width=True, hide_index=True)
        st.download_button(
            "Download State Breakdown (CSV)",
            show.to_csv(index=False).encode("utf-8"),
            "state_breakdown.csv",
            "text/csv",
        )


if __name__ == "__main__":
    main()

