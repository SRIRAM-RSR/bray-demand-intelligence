"""Pages 4, 5, 6 & 8: Event Intelligence, Scenario Lab, Root Cause Analysis & Event Validation."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from app.data_access import (
    load_anomalies,
    load_country_weekly_demand,
    load_event_register,
    load_events,
    load_fred_series,
    load_future_forecasts,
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
from src.event_impact.impact_analyzer import analyze_historical_event_impact
from src.scenario_engine.simulator import SCENARIO_MULTIPLIERS, run_event_scenario


def render_event_intelligence() -> None:
    render_page_banner(
        "Event Intelligence",
        "External Market Events, Trade Policy, Supply-Chain Disruptions & FRED Commodity Series",
    )

    events_df = load_events()
    fred_df = load_fred_series()

    if events_df.empty:
        st.warning("No market events ingested yet. Run `python scripts/run_pipeline.py`.")
        return

    col1, col2, col3 = st.columns(3)
    cats = ["All"] + sorted(events_df["event_category"].dropna().unique().tolist())
    sel_cat = col1.selectbox("Event Category", cats)
    impacts = ["All"] + sorted(events_df["potential_impact"].dropna().unique().tolist())
    sel_imp = col2.selectbox("Potential Impact", impacts)
    search_q = col3.text_input("Search Events", "")

    view = events_df.copy()
    if sel_cat != "All":
        view = view[view["event_category"] == sel_cat]
    if sel_imp != "All":
        view = view[view["potential_impact"] == sel_imp]
    if search_q:
        mask = view["event_title"].str.contains(search_q, case=False, na=False) | view["event_description"].str.contains(search_q, case=False, na=False)
        view = view[mask]

    c1, c2, c3 = st.columns(3)
    c1.metric("Filtered Events", f"{len(view):,}")
    c2.metric("High-Impact Events", f"{int((view['potential_impact'] == 'HIGH').sum()):,}")
    c3.metric("Avg Evidence Confidence", f"{view['confidence_score'].mean()*100:.1f}%" if not view.empty else "N/A")

    st.dataframe(
        view[
            [
                "event_id",
                "occurrence_date",
                "event_title",
                "event_category",
                "geography",
                "event_direction",
                "potential_impact",
                "confidence_score",
                "source_name",
                "source_url",
            ]
        ],
        use_container_width=True,
        hide_index=True,
        alt="Filtered market events with category, impact, geography, and evidence",
    )

    if not fred_df.empty:
        st.subheader("FRED Macro & Commodity Reference Series")
        sel_series = st.selectbox("Select FRED Series", sorted(fred_df["series_id"].unique().tolist()))
        s_df = fred_df[fred_df["series_id"] == sel_series].sort_values("date")
        fig = px.line(s_df, x="date", y="value", title=f"{sel_series} — {s_df['series_title'].iloc[0]}")
        st.plotly_chart(
            style_plotly(fig),
            use_container_width=True,
            alt=f"Historical reference values for FRED series {sel_series}",
        )


def render_scenario_lab(filtered_profiles: pd.DataFrame) -> None:
    render_page_banner(
        "Event Impact & Scenario Lab",
        "Forward-Looking Scenario Simulation with Transparent Chronos-2 Baseline vs Event Adjustment",
    )

    future_df = load_future_forecasts()
    if future_df.empty:
        st.warning("Future forecasts not available. Run the forecasting pipeline first.")
        return

    c1, c2, c3 = st.columns(3)
    event_type = c1.selectbox("Scenario Event Type", list(SCENARIO_MULTIPLIERS.keys()))
    severity = c2.selectbox("Scenario Severity", ["Baseline", "Moderate", "Severe"], index=1)
    geography = c3.text_input("Target Geography", "United Kingdom / Europe")

    event_title = st.text_input("Scenario Title", f"{event_type} ({severity})")
    default_pct = SCENARIO_MULTIPLIERS[event_type][severity] * 100.0
    custom_pct = st.slider(
        "Estimated Event Impact Adjustment (%)",
        min_value=-50.0,
        max_value=50.0,
        value=float(default_pct),
        step=1.0,
        help="Transparently separated from Chronos-2 baseline forecast.",
    )

    affected_skus = filtered_profiles["sku_id"].tolist() if not filtered_profiles.empty else None
    scn_df, meta = run_event_scenario(
        baseline_forecast_df=future_df,
        event_type=event_type,
        event_title=event_title,
        severity=severity,
        custom_pct_override=custom_pct,
        affected_skus=affected_skus,
        geography=geography,
    )

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Chronos-2 Baseline Total", f"{meta['baseline_total_demand']:,.0f}")
    m2.metric("Estimated Event Adjustment", f"{meta['net_impact_qty']:+,.0f}")
    m3.metric("Scenario-Adjusted Total", f"{meta['adjusted_total_demand']:,.0f}")
    m4.metric("Affected SKUs", f"{meta['affected_skus_count']:,}")

    agg = (
        scn_df.groupby("week_start", as_index=False)[["chronos2_baseline_p50", "scenario_adjusted_p50", "scenario_p10", "scenario_p90"]]
        .sum()
        .sort_values("week_start")
    )
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=agg["week_start"],
            y=agg["chronos2_baseline_p50"],
            name="Chronos-2 Baseline",
            line=dict(color=ACCENT_BLUE, width=3),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=agg["week_start"],
            y=agg["scenario_adjusted_p50"],
            name=f"Scenario Adjusted ({custom_pct:+.1f}%)",
            line=dict(color=ACCENT_ORANGE, width=3, dash="dash"),
            fill="tonexty",
            fillcolor="rgba(245, 158, 11, 0.18)",
        )
    )
    fig.update_layout(title=f"Scenario Comparison: {event_title}", xaxis_title="Forecast Week", yaxis_title="Portfolio Units")
    st.plotly_chart(
        style_plotly(fig),
        use_container_width=True,
        alt=f"Chronos-2 baseline and scenario-adjusted demand for {event_title}",
    )

    st.caption("Note: Chronos-2 baseline predictions are preserved unchanged; event adjustment is applied as a separate transparent layer.")


def render_root_cause_analysis(filtered_profiles: pd.DataFrame) -> None:
    render_page_banner(
        "Root Cause Analysis & Historical Event Impact",
        "Demand Anomalies, Interrupted Time-Series (ITS) Counterfactuals & Event Timelines",
    )

    weekly_df = load_weekly_demand()
    country_df = load_country_weekly_demand()
    events_df = load_events()
    anomalies_df = load_anomalies()

    if weekly_df.empty or events_df.empty:
        st.warning("Demand or event data missing. Run the pipeline first.")
        return

    col1, col2, col3 = st.columns(3)
    ev_titles = events_df["event_title"].tolist()
    sel_ev_title = col1.selectbox("Select Historical Market Event", ev_titles)
    ev_row = events_df[events_df["event_title"] == sel_ev_title].iloc[0]

    countries = ["Portfolio Total"] + sorted(country_df["country"].dropna().unique().tolist()) if not country_df.empty else ["Portfolio Total"]
    sel_country = col2.selectbox("Geographic Scope", countries)
    win_weeks = col3.slider("Before/After Window (Weeks)", 4, 16, 8)

    res = analyze_historical_event_impact(
        weekly_demand=weekly_df,
        event_date=ev_row["occurrence_date"],
        window_weeks=win_weeks,
        country_weekly_df=country_df,
        target_country=None if sel_country == "Portfolio Total" else sel_country,
    )

    if not res.get("sufficient_data"):
        st.info(res.get("conclusion", "Insufficient data around this event date."))
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Pre-Event Mean / Wk", f"{res['pre_event_mean']:,.1f}")
        c2.metric("Post-Event Mean / Wk", f"{res['post_event_mean']:,.1f}", delta=f"{res['pct_deviation']:+.1f}%")
        c3.metric("ITS Level Shift", f"{res['its_level_shift']:+,.1f}")
        c4.metric("ITS p-value", f"{res['its_p_value']:.4f}")

        st.info(f"**Analytical Summary ({res['evidence_quality']}):** {res['conclusion']}")

        s_df = res["series_df"]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=s_df["week_start"], y=s_df["demand"], name="Observed Demand", line=dict(color=SLATE_MUTED, width=2)))
        fig.add_trace(go.Scatter(x=s_df["week_start"], y=s_df["counterfactual"], name="ITS Counterfactual Trend", line=dict(color=ACCENT_TEAL, width=2, dash="dot")))
        fig.add_vline(x=pd.to_datetime(ev_row["occurrence_date"]), line_dash="dash", line_color="#EF4444")
        fig.update_layout(title=f"Event Impact Window: {sel_ev_title} ({sel_country})")
        st.plotly_chart(
            style_plotly(fig),
            use_container_width=True,
            alt=f"Observed demand and estimated counterfactual around {sel_ev_title}",
        )

    if not anomalies_df.empty:
        st.subheader("Top Detected SKU Demand Anomalies")
        skus = set(filtered_profiles["sku_id"].tolist()) if not filtered_profiles.empty else set(anomalies_df["sku_id"].tolist())
        sub_anom = anomalies_df[anomalies_df["sku_id"].isin(skus)].sort_values("z_score", key=abs, ascending=False).head(50)
        st.dataframe(
            sub_anom,
            use_container_width=True,
            hide_index=True,
            alt="SKU demand anomalies ranked by absolute z-score",
        )


def render_event_validation() -> None:
    render_page_banner(
        "Event Outcome Validation",
        "Event Prediction Register: Predicted Impact vs Observed Post-Event Demand",
    )

    reg_df = load_event_register()
    if reg_df.empty:
        st.warning("Event Prediction Register is empty. Run `python scripts/run_pipeline.py`.")
        return

    completed = reg_df[reg_df["status"] == "COMPLETED"]
    pending = reg_df[reg_df["status"] != "COMPLETED"]

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Registered Events", f"{len(reg_df):,}")
    c2.metric("Completed Evaluations", f"{len(completed):,}")
    c3.metric("Pending Observations", f"{len(pending):,}")
    if not completed.empty and completed["direction_match"].notna().any():
        acc = completed["direction_match"].dropna().mean() * 100.0
        c4.metric("Directional Hit Rate", f"{acc:.1f}%")
    else:
        c4.metric("Directional Hit Rate", "N/A")

    st.dataframe(
        reg_df,
        use_container_width=True,
        hide_index=True,
        alt="Event impact predictions and observed outcome validation",
    )
