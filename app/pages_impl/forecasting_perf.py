"""Pages 3 & 7: SKU Forecasting and Forecast Performance."""

from __future__ import annotations

import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.data_access import (
    load_backtest_predictions,
    load_future_forecasts,
    load_json_report,
    load_leaderboard,
    load_sku_profiles,
    load_weekly_demand,
)
from app.styles.theme import ACCENT_BLUE, ACCENT_ORANGE, SLATE_MUTED, render_page_banner, style_plotly


def render_sku_forecasting(filtered_profiles: pd.DataFrame) -> None:
    render_page_banner(
        "SKU Forecasting",
        "Interactive SKU-Level Chronos-2 Probabilistic Forecasts vs Baselines",
    )

    future_df = load_future_forecasts()
    weekly_df = load_weekly_demand()
    if future_df.empty or weekly_df.empty:
        st.warning("Forecast outputs not available yet. Run the forecasting pipeline first.")
        return

    forecasted_skus = sorted(future_df["sku_id"].unique().tolist())
    eligible_filtered = [s for s in filtered_profiles["sku_id"].tolist() if s in set(forecasted_skus)]
    if not eligible_filtered:
        eligible_filtered = forecasted_skus

    col_sel1, col_sel2, col_sel3 = st.columns([2, 1, 1])
    with col_sel1:
        selected_sku = st.selectbox("Select SKU", eligible_filtered, index=0)
    with col_sel2:
        avail_models = sorted(future_df["model_name"].unique().tolist())
        selected_models = st.multiselect("Models to Compare", avail_models, default=[m for m in ["Chronos-2", "MovingAverage"] if m in avail_models])
    with col_sel3:
        max_h = int(future_df["horizon_step"].max()) if "horizon_step" in future_df.columns else 4
        horizon_filter = st.slider("Forecast Horizon (Weeks)", min_value=1, max_value=max_h, value=max_h)

    sku_prof = filtered_profiles[filtered_profiles["sku_id"] == selected_sku]
    if not sku_prof.empty:
        p = sku_prof.iloc[0]
        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Product Family", str(p.get("product_family", ""))[:24])
        m2.metric("Primary Country", str(p.get("primary_country", "")))
        m3.metric("SBC Class", str(p.get("sbc_class", "")))
        m4.metric("Avg Weekly Demand", f"{p.get('avg_demand', 0):.2f}")
        m5.metric("Zero-Demand %", f"{p.get('zero_demand_pct', 0)*100:.1f}%")

    hist = weekly_df[weekly_df["sku_id"] == selected_sku].sort_values("week_start")
    fut = future_df[(future_df["sku_id"] == selected_sku) & (future_df["horizon_step"] <= horizon_filter)].sort_values("week_start")

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=hist["week_start"],
            y=hist["demand"],
            name="Historical Demand",
            line=dict(color=SLATE_MUTED, width=2),
        )
    )

    palette = {
        "Chronos-2": ACCENT_BLUE,
        "MovingAverage": SLATE_MUTED,
        "CrostonSBA": ACCENT_ORANGE,
        "LightGBM": "#A78BFA",
        "SeasonalNaive": "#CBD5E1",
    }
    for m_name in selected_models:
        m_df = fut[fut["model_name"] == m_name]
        if m_df.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=m_df["week_start"],
                y=m_df["forecast_p50"],
                name=f"{m_name} (p50)",
                line=dict(color=palette.get(m_name, "#0284C7"), width=2.5),
                mode="lines+markers",
            )
        )
        if m_name == "Chronos-2":
            fig.add_trace(
                go.Scatter(
                    x=pd.concat([m_df["week_start"], m_df["week_start"][::-1]]),
                    y=pd.concat([m_df["forecast_p90"], m_df["forecast_p10"][::-1]]),
                    fill="toself",
                    fillcolor="rgba(96, 165, 250, 0.16)",
                    line=dict(color="rgba(96, 165, 250, 0)"),
                    name="Chronos-2 80% Interval (p10-p90)",
                )
            )

    fig.update_layout(title=f"SKU {selected_sku} — Historical Demand & Multi-Model Forecast", xaxis_title="Week", yaxis_title="Units")
    st.plotly_chart(
        style_plotly(fig),
        use_container_width=True,
        alt=f"Historical demand and selected forecasts for SKU {selected_sku}",
    )

    st.subheader("Forecast Output Table & Download")
    st.dataframe(
        fut[
            [
                "sku_id",
                "week_start",
                "horizon_step",
                "model_name",
                "forecast_p10",
                "forecast_p50",
                "forecast_p90",
            ]
        ],
        use_container_width=True,
        hide_index=True,
        alt=f"Forecast ranges by week and model for SKU {selected_sku}",
    )
    st.download_button(
        "Download SKU Forecast CSV",
        data=fut.to_csv(index=False).encode("utf-8"),
        file_name=f"bray_forecast_{selected_sku}.csv",
        mime="text/csv",
    )


def render_forecast_performance() -> None:
    render_page_banner(
        "Forecast Performance & Backtesting",
        "Chronological Rolling-Origin Evaluation: Chronos-2 vs Moving Average & Challenger Models",
    )

    lb_df = load_leaderboard()
    bt_df = load_backtest_predictions()
    comp = load_json_report("chronos2_vs_ma_summary.json")

    if lb_df.empty or bt_df.empty:
        st.warning("Backtest results not found. Run `python scripts/run_pipeline.py` without `--skip-backtest`.")
        return

    if comp:
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Chronos-2 WAPE", f"{comp['primary_wape']*100:.2f}%")
        c2.metric("Moving Avg WAPE", f"{comp['baseline_wape']*100:.2f}%")
        c3.metric("Relative Improvement", f"{comp['wape_pct_improvement']:+.2f}%")
        c4.metric("SKU Win Rate", f"{comp['sku_win_rate_pct']:.1f}%")
        c5.metric("SKUs Improved / Deteriorated", f"{comp['skus_improved']} / {comp['skus_deteriorated']}")

    st.subheader("Model Leaderboard")
    st.dataframe(
        lb_df,
        use_container_width=True,
        hide_index=True,
        alt="Forecast accuracy metrics by model",
    )

    col_l, col_r = st.columns(2)
    with col_l:
        fig_wape = px.bar(lb_df, x="model_name", y="wape", color="model_name", title="Portfolio WAPE by Model (Lower is Better)")
        st.plotly_chart(
            style_plotly(fig_wape),
            use_container_width=True,
            alt="Portfolio WAPE comparison across forecasting models",
        )

    with col_r:
        if "sbc_class" in bt_df.columns:
            seg = (
                bt_df.assign(abs_err=lambda d: (d["forecast_p50"] - d["actual"]).abs())
                .groupby(["sbc_class", "model_name"], as_index=False)
                .agg(abs_err=("abs_err", "sum"), actual=("actual", "sum"))
            )
            seg["wape"] = seg["abs_err"] / seg["actual"].clip(lower=1e-6)
            fig_seg = px.bar(seg, x="sbc_class", y="wape", color="model_name", barmode="group", title="WAPE by SBC Demand Segment")
            st.plotly_chart(
                style_plotly(fig_seg),
                use_container_width=True,
                alt="Forecast WAPE by demand segment and model",
            )

    if "horizon_step" in bt_df.columns:
        hz = (
            bt_df.assign(abs_err=lambda d: (d["forecast_p50"] - d["actual"]).abs())
            .groupby(["horizon_step", "model_name"], as_index=False)
            .agg(abs_err=("abs_err", "sum"), actual=("actual", "sum"))
        )
        hz["wape"] = hz["abs_err"] / hz["actual"].clip(lower=1e-6)
        fig_hz = px.line(hz, x="horizon_step", y="wape", color="model_name", markers=True, title="WAPE by Forecast Horizon Step (Weeks 1–4)")
        st.plotly_chart(
            style_plotly(fig_hz),
            use_container_width=True,
            alt="Forecast WAPE by horizon step for each model",
        )
