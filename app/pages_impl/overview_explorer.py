"""Pages 1 & 2: Executive Overview and Demand Explorer."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.data_access import (
    load_events,
    load_future_forecasts,
    load_json_report,
    load_leaderboard,
    load_sku_profiles,
    load_weekly_demand,
)
from app.styles.theme import (
    ACCENT_BLUE,
    ACCENT_ORANGE,
    ACCENT_TEAL,
    SLATE_MUTED,
    render_page_banner,
    style_plotly,
)


def render_executive_overview(filtered_profiles: pd.DataFrame) -> None:
    render_page_banner(
        "Executive Overview",
        "Portfolio Demand Health, Chronos-2 Performance vs Moving Average & Active Market Signals",
    )

    weekly_df = load_weekly_demand()
    future_df = load_future_forecasts()
    lb_df = load_leaderboard()
    events_df = load_events()
    dq = load_json_report("data_quality_report.json")
    comp = load_json_report("chronos2_vs_ma_summary.json")
    ch_meta = load_json_report("chronos2_run_meta.json")

    if weekly_df.empty or filtered_profiles.empty:
        st.warning("No pipeline outputs found. Run `python scripts/run_pipeline.py` to populate the lakehouse.")
        return

    skus = filtered_profiles["sku_id"].unique().tolist()
    sub_weekly = weekly_df[weekly_df["sku_id"].isin(skus)]

    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("SKUs Monitored", f"{len(filtered_profiles):,}")
    c2.metric("Total Historical Demand", f"{sub_weekly['demand'].sum():,.0f}")
    c3.metric("Forecast Horizon", f"{ch_meta.get('horizon', 4)} Weeks")
    ch_wape = comp.get("primary_wape")
    ma_wape = comp.get("baseline_wape")
    wape_imp = comp.get("wape_pct_improvement")
    c4.metric(
        "Chronos-2 WAPE",
        f"{ch_wape*100:.2f}%" if ch_wape is not None else "N/A",
        delta=f"{wape_imp:+.1f}% vs MA" if wape_imp is not None else None,
    )
    c5.metric(
        "Moving Avg WAPE",
        f"{ma_wape*100:.2f}%" if ma_wape is not None else "N/A",
    )
    inc_cnt = int((filtered_profiles["trend_direction"] == "INCREASING").sum())
    dec_cnt = int((filtered_profiles["trend_direction"] == "DECREASING").sum())
    c6.metric("Trend (Up / Down)", f"{inc_cnt} / {dec_cnt}")

    c7, c8, c9, c10 = st.columns(4)
    c7.metric("Active Market Events", f"{len(events_df):,}")
    high_ev = int((events_df["potential_impact"] == "HIGH").sum()) if not events_df.empty else 0
    c8.metric("High-Impact Events", f"{high_ev:,}")
    c9.metric("SKU Win Rate vs MA", f"{comp.get('sku_win_rate_pct', 0):.1f}%" if comp else "N/A")
    dq_status = f"Clean ({dq.get('valid_silver_rows', 0):,} rows)" if dq else "Pending"
    c10.metric("Data Quality Status", dq_status)

    # Portfolio historical demand + Chronos-2 & MA future forecast
    hist_port = sub_weekly.groupby("week_start", as_index=False)["demand"].sum().sort_values("week_start")
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=hist_port["week_start"],
            y=hist_port["demand"],
            name="Historical Actual Demand",
            line=dict(color=SLATE_MUTED, width=2),
        )
    )

    if not future_df.empty:
        sub_fut = future_df[future_df["sku_id"].isin(skus)]
        for model_name, color, dash in [
            ("Chronos-2", ACCENT_BLUE, "solid"),
            ("MovingAverage", SLATE_MUTED, "dash"),
        ]:
            m_df = (
                sub_fut[sub_fut["model_name"] == model_name]
                .groupby("week_start", as_index=False)[["forecast_p50", "forecast_p10", "forecast_p90"]]
                .sum()
                .sort_values("week_start")
            )
            if not m_df.empty:
                fig.add_trace(
                    go.Scatter(
                        x=m_df["week_start"],
                        y=m_df["forecast_p50"],
                        name=f"{model_name} Forecast",
                        line=dict(color=color, width=2.5, dash=dash),
                    )
                )
                if model_name == "Chronos-2":
                    fig.add_trace(
                        go.Scatter(
                            x=pd.concat([m_df["week_start"], m_df["week_start"][::-1]]),
                            y=pd.concat([m_df["forecast_p90"], m_df["forecast_p10"][::-1]]),
                            fill="toself",
                            fillcolor="rgba(96, 165, 250, 0.16)",
                            line=dict(color="rgba(96, 165, 250, 0)"),
                            name="Chronos-2 80% Interval",
                        )
                    )

    fig.update_layout(title="Portfolio Weekly Demand & Forward Forecast", xaxis_title="Week", yaxis_title="Units")
    st.plotly_chart(
        style_plotly(fig),
        use_container_width=True,
        alt="Portfolio weekly demand history with Chronos-2 and moving-average forecasts",
    )

    col_l, col_r = st.columns(2)
    with col_l:
        sbc_counts = filtered_profiles["sbc_class"].value_counts().reset_index()
        sbc_counts.columns = ["SBC Class", "SKU Count"]
        fig_sbc = px.bar(
            sbc_counts,
            x="SBC Class",
            y="SKU Count",
            color="SBC Class",
            title="SBC Demand Classification Distribution",
            color_discrete_sequence=[ACCENT_BLUE, ACCENT_TEAL, ACCENT_ORANGE, "#F87171"],
        )
        st.plotly_chart(
            style_plotly(fig_sbc),
            use_container_width=True,
            alt="SKU counts across SBC demand classifications",
        )

    with col_r:
        if not lb_df.empty:
            st.subheader("Model Leaderboard (Rolling-Origin Backtest)")
            disp_lb = lb_df[["model_name", "wape", "mae", "rmse", "bias", "mase", "n_skus"]].copy()
            disp_lb["wape"] = (disp_lb["wape"] * 100).round(2).astype(str) + "%"
            disp_lb["bias"] = (disp_lb["bias"] * 100).round(2).astype(str) + "%"
            st.dataframe(
                disp_lb,
                use_container_width=True,
                hide_index=True,
                alt="Rolling-origin forecast model leaderboard",
            )


def render_demand_explorer(filtered_profiles: pd.DataFrame) -> None:
    render_page_banner(
        "Demand Explorer",
        "Explore Historical Demand, Intermittency (ADI / CV²), Trend & Geographic Breakdown",
    )

    if filtered_profiles.empty:
        st.info("No SKU profiles available for the current filter selection.")
        return

    c1, c2, c3 = st.columns(3)
    c1.metric("Filtered SKUs", f"{len(filtered_profiles):,}")
    c2.metric("Median Zero-Demand %", f"{filtered_profiles['zero_demand_pct'].median()*100:.1f}%")
    c3.metric("Forecast-Eligible SKUs", f"{int(filtered_profiles['is_forecast_eligible'].sum()):,}")

    # SBC Scatter (ADI vs CV²)
    fig_scatter = px.scatter(
        filtered_profiles.head(2000),
        x="adi",
        y="cv2",
        color="sbc_class",
        hover_data=["sku_id", "product_family", "total_demand", "zero_demand_pct"],
        title="Syntetos-Boylan-Croston (SBC) Demand Matrix (ADI vs CV²)",
        log_y=True,
    )
    fig_scatter.add_vline(x=1.32, line_dash="dash", line_color="#475569")
    fig_scatter.add_hline(y=0.49, line_dash="dash", line_color="#475569")
    st.plotly_chart(
        style_plotly(fig_scatter),
        use_container_width=True,
        alt="SKU demand variability by average demand interval and squared coefficient of variation",
    )

    # Top Product Families & Countries
    col_a, col_b = st.columns(2)
    with col_a:
        fam = (
            filtered_profiles.groupby("product_family", as_index=False)["total_demand"]
            .sum()
            .sort_values("total_demand", ascending=False)
            .head(15)
        )
        fig_fam = px.bar(fam, x="total_demand", y="product_family", orientation="h", title="Top 15 Product Families by Demand")
        st.plotly_chart(
            style_plotly(fig_fam),
            use_container_width=True,
            alt="Top product families ranked by total demand",
        )

    with col_b:
        ctry = (
            filtered_profiles.groupby("primary_country", as_index=False)["total_demand"]
            .sum()
            .sort_values("total_demand", ascending=False)
            .head(15)
        )
        fig_ctry = px.bar(ctry, x="total_demand", y="primary_country", orientation="h", title="Top 15 Countries by Demand")
        st.plotly_chart(
            style_plotly(fig_ctry),
            use_container_width=True,
            alt="Top countries ranked by total demand",
        )

    st.subheader("SKU Demand Profiles Table")
    st.dataframe(
        filtered_profiles[
            [
                "sku_id",
                "product_family",
                "primary_country",
                "sbc_class",
                "trend_direction",
                "total_demand",
                "avg_demand",
                "zero_demand_pct",
                "adi",
                "cv2",
                "is_forecast_eligible",
            ]
        ].sort_values("total_demand", ascending=False),
        use_container_width=True,
        hide_index=True,
        alt="Filtered SKU demand profiles with trend, classification, and eligibility",
    )
