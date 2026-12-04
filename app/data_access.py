"""Cached DuckDB & Parquet Data Access Layer for the Streamlit UI."""

from __future__ import annotations

import json
from pathlib import Path
import sys
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import load_settings


@st.cache_resource
def get_settings():
    return load_settings()


def _read_parquet_safe(path: Path) -> pd.DataFrame:
    if path.exists():
        return pd.read_parquet(path)
    return pd.DataFrame()


@st.cache_data(ttl=300)
def load_weekly_demand() -> pd.DataFrame:
    s = get_settings()
    df = _read_parquet_safe(s.paths.gold_dir / "weekly_sku_demand.parquet")
    if not df.empty:
        df["week_start"] = pd.to_datetime(df["week_start"])
    return df


@st.cache_data(ttl=300)
def load_country_weekly_demand() -> pd.DataFrame:
    s = get_settings()
    df = _read_parquet_safe(s.paths.gold_dir / "weekly_country_demand.parquet")
    if not df.empty:
        df["week_start"] = pd.to_datetime(df["week_start"])
    return df


@st.cache_data(ttl=300)
def load_sku_profiles() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.gold_dir / "sku_demand_profiles.parquet")


@st.cache_data(ttl=300)
def load_anomalies() -> pd.DataFrame:
    s = get_settings()
    df = _read_parquet_safe(s.paths.gold_dir / "demand_anomalies.parquet")
    if not df.empty:
        df["week_start"] = pd.to_datetime(df["week_start"])
    return df


@st.cache_data(ttl=300)
def load_future_forecasts() -> pd.DataFrame:
    s = get_settings()
    df = _read_parquet_safe(s.paths.forecasts_dir / "future_forecasts.parquet")
    if not df.empty:
        df["week_start"] = pd.to_datetime(df["week_start"])
    return df


@st.cache_data(ttl=300)
def load_backtest_predictions() -> pd.DataFrame:
    s = get_settings()
    df = _read_parquet_safe(s.paths.forecasts_dir / "backtest_predictions.parquet")
    if not df.empty:
        df["week_start"] = pd.to_datetime(df["week_start"])
    return df


@st.cache_data(ttl=300)
def load_leaderboard() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.forecasts_dir / "model_leaderboard.parquet")


@st.cache_data(ttl=300)
def load_events() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.events_dir / "market_events.parquet")


@st.cache_data(ttl=300)
def load_fred_series() -> pd.DataFrame:
    s = get_settings()
    df = _read_parquet_safe(s.paths.events_dir / "fred_macro_series.parquet")
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df


@st.cache_data(ttl=300)
def load_event_register() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.events_dir / "event_prediction_register.parquet")


@st.cache_data(ttl=300)
def load_driver_taxonomy() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.data_dir / "research/driver_taxonomy.parquet")


@st.cache_data(ttl=300)
def load_evidence_registry() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.data_dir / "research/evidence_registry.parquet")


@st.cache_data(ttl=300)
def load_knowledge_graph() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.data_dir / "knowledge_graph/kg_relationships.parquet")


@st.cache_data(ttl=300)
def load_pilot_results() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.data_dir / "industrial_proxies/pilot_causal_results.parquet")


@st.cache_data(ttl=300)
def load_fred_industrial_panel() -> pd.DataFrame:
    s = get_settings()
    df = _read_parquet_safe(s.paths.data_dir / "industrial_proxies/fred_industrial_panel.parquet")
    if not df.empty:
        df["date"] = pd.to_datetime(df["date"])
    return df


@st.cache_data(ttl=300)
def load_comtrade_hs8481() -> pd.DataFrame:
    s = get_settings()
    return _read_parquet_safe(s.paths.data_dir / "industrial_proxies/comtrade_hs8481_valves.parquet")


@st.cache_data(ttl=300)
def load_oil_shocks() -> pd.DataFrame:
    s = get_settings()
    df = _read_parquet_safe(s.paths.events_dir / "oil_market_shocks.parquet")
    if not df.empty and "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df


@st.cache_data(ttl=300)
def load_json_report(filename: str) -> dict:
    s = get_settings()
    p = s.paths.reports_dir / filename
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return {}


@st.cache_data(ttl=60)
def load_pipeline_runs() -> pd.DataFrame:
    s = get_settings()
    if not s.paths.duckdb_path.exists():
        return pd.DataFrame()
    import duckdb
    con = duckdb.connect(str(s.paths.duckdb_path), read_only=True)
    try:
        tables = con.execute("SHOW TABLES").df()["name"].tolist()
        if "pipeline_runs" not in tables:
            return pd.DataFrame()
        return con.execute("SELECT * FROM pipeline_runs ORDER BY executed_at DESC").df()
    finally:
        con.close()
