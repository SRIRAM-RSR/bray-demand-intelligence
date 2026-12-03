"""Pages 9 & 10: Data & Pipeline Operations and Model & System Configuration."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from app.data_access import get_settings, load_json_report, load_pipeline_runs
from app.styles.theme import render_page_banner
from src.ingestion.erp_adapter import get_erp_integration_spec


def render_data_operations() -> None:
    render_page_banner(
        "Data & Pipeline Operations",
        "Lakehouse Quality Audits, Pipeline Run History & Bray ERP / Custom Upload Adapter",
    )

    dq = load_json_report("data_quality_report.json")
    runs_df = load_pipeline_runs()

    if dq:
        st.subheader("Latest Data-Quality Audit (Bronze -> Silver)")
        c1, c2, c3, c4, c5 = st.columns(5)
        c1.metric("Raw Rows", f"{dq.get('total_raw_rows', 0):,}")
        c2.metric("Valid Silver Rows", f"{dq.get('valid_silver_rows', 0):,}")
        c3.metric("Distinct SKUs", f"{dq.get('distinct_skus', 0):,}")
        c4.metric("Cancelled / Neg Rows", f"{dq.get('cancelled_or_negative_rows', 0):,}")
        c5.metric("Duplicates Dropped", f"{dq.get('dropped_duplicate_rows', 0):,}")
        st.json(dq)

    if not runs_df.empty:
        st.subheader("Pipeline Execution History (DuckDB Audit Log)")
        st.dataframe(
            runs_df,
            use_container_width=True,
            hide_index=True,
            alt="Pipeline execution history and audit results",
        )

    st.subheader("Upload Custom CSV / Excel or Bray ERP Export")
    uploaded = st.file_uploader("Upload Demand Export (.csv or .xlsx)", type=["csv", "xlsx"])
    if uploaded is not None:
        if uploaded.name.endswith(".csv"):
            preview = pd.read_csv(uploaded, nrows=20)
        else:
            preview = pd.read_excel(uploaded, nrows=20, engine="openpyxl")
        st.success(f"Loaded preview of `{uploaded.name}` ({len(preview.columns)} columns).")
        st.dataframe(
            preview,
            use_container_width=True,
            hide_index=True,
            alt=f"Preview of uploaded demand export {uploaded.name}",
        )

    with st.expander("Bray ERP Integration Specification"):
        st.json(get_erp_integration_spec())


def render_system_config() -> None:
    render_page_banner(
        "Model & System Configuration",
        "Chronos-2 Checkpoint, Forecasting Parameters, Hardware Profile & Backtest Settings",
    )

    settings = get_settings()
    ch_meta = load_json_report("chronos2_run_meta.json")

    if ch_meta:
        st.subheader("Latest Chronos-2 Execution Metadata")
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Model Checkpoint", str(ch_meta.get("model_id", "amazon/chronos-2")))
        c2.metric("Execution Device", str(ch_meta.get("device", "cpu")).upper())
        c3.metric("SKUs Forecasted", f"{ch_meta.get('skus_forecasted', 0):,}")
        c4.metric("Runtime (sec)", f"{ch_meta.get('elapsed_seconds', 0):.2f}s")

    st.subheader("Active Configuration (configs/settings.yaml)")
    st.json(settings.model_dump(mode="json"))
