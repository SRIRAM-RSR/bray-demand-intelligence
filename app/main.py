"""Bray Demand Intelligence — Enterprise Streamlit Application (10 Pages)."""

from __future__ import annotations

from pathlib import Path
import sys
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.data_access import load_sku_profiles
from app.pages_impl.events_scenarios import (
    render_event_intelligence,
    render_event_validation,
    render_root_cause_analysis,
    render_scenario_lab,
)
from app.pages_impl.forecasting_perf import render_forecast_performance, render_sku_forecasting
from app.pages_impl.ops_config import render_data_operations, render_system_config
from app.pages_impl.overview_explorer import render_demand_explorer, render_executive_overview
from app.styles.theme import apply_enterprise_theme


st.set_page_config(
    page_title="Bray Demand Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)
apply_enterprise_theme()

PAGES = [
    "1. Executive Overview",
    "2. Demand Explorer",
    "3. SKU Forecasting",
    "4. Event Intelligence",
    "5. Event Impact & Scenario Lab",
    "6. Root Cause Analysis",
    "7. Forecast Performance",
    "8. Event Outcome Validation",
    "9. Data & Pipeline Operations",
    "10. Model & System Configuration",
]

with st.sidebar:
    st.title("BRAY DEMAND INTELLIGENCE")
    st.caption("Predict Demand. Understand Markets. Explain Every Change.")
    st.divider()
    selected_page = st.radio("Navigation", PAGES, label_visibility="collapsed")
    st.divider()
    st.subheader("Global Filters")

    profiles_df = load_sku_profiles()
    if not profiles_df.empty:
        sbc_opts = sorted(profiles_df["sbc_class"].dropna().unique().tolist())
        sel_sbc = st.multiselect("SBC Demand Class", sbc_opts, default=sbc_opts)

        country_opts = ["All"] + sorted(profiles_df["primary_country"].dropna().unique().tolist())
        sel_country = st.selectbox("Primary Country", country_opts)

        eligible_only = st.checkbox("Forecast-Eligible SKUs Only", value=True)

        filtered = profiles_df[profiles_df["sbc_class"].isin(sel_sbc)].copy()
        if sel_country != "All":
            filtered = filtered[filtered["primary_country"] == sel_country]
        if eligible_only:
            filtered = filtered[filtered["is_forecast_eligible"]]
    else:
        filtered = profiles_df

    st.caption(f"Active SKUs in scope: {len(filtered):,}")


if selected_page == PAGES[0]:
    render_executive_overview(filtered)
elif selected_page == PAGES[1]:
    render_demand_explorer(filtered)
elif selected_page == PAGES[2]:
    render_sku_forecasting(filtered)
elif selected_page == PAGES[3]:
    render_event_intelligence()
elif selected_page == PAGES[4]:
    render_scenario_lab(filtered)
elif selected_page == PAGES[5]:
    render_root_cause_analysis(filtered)
elif selected_page == PAGES[6]:
    render_forecast_performance()
elif selected_page == PAGES[7]:
    render_event_validation()
elif selected_page == PAGES[8]:
    render_data_operations()
elif selected_page == PAGES[9]:
    render_system_config()
