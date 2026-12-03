"""Tests for Event Impact Analysis, Scenario Simulation, and ERP Adapter."""

from __future__ import annotations

import pandas as pd

from src.event_impact.impact_analyzer import analyze_historical_event_impact
from src.ingestion.erp_adapter import ERPAdapter
from src.scenario_engine.simulator import run_event_scenario


def test_historical_event_impact_its():
    dates = pd.date_range("2024-01-01", periods=24, freq="W-MON")
    demand = [100.0] * 12 + [150.0] * 12
    weekly = pd.DataFrame({"sku_id": ["S1"] * 24, "week_start": dates, "demand": demand})

    res = analyze_historical_event_impact(weekly, event_date=dates[12], window_weeks=8)
    assert res["sufficient_data"] is True
    assert res["pct_deviation"] > 40.0
    assert res["its_level_shift"] > 30.0


def test_scenario_engine_preserves_baseline_separately():
    fut = pd.DataFrame(
        {
            "sku_id": ["S1", "S1"],
            "week_start": pd.to_datetime(["2025-01-06", "2025-01-13"]),
            "horizon_step": [1, 2],
            "model_name": ["Chronos-2", "Chronos-2"],
            "forecast_p10": [80.0, 80.0],
            "forecast_p50": [100.0, 100.0],
            "forecast_p90": [120.0, 120.0],
        }
    )
    scn_df, meta = run_event_scenario(fut, event_type="Import Tariff Increase", event_title="Tariff +10%", severity="Moderate", custom_pct_override=10.0)
    assert (scn_df["chronos2_baseline_p50"] == 100.0).all()
    assert (scn_df["scenario_adjusted_p50"] == 110.0).all()
    assert meta["net_impact_qty"] == 20.0


def test_erp_adapter_maps_bray_schema():
    raw = pd.DataFrame(
        {
            "sku_id": ["BRY-01"],
            "product_family": ["Butterfly Valve"],
            "valve_type": ["Series 30"],
            "sales_order_date": ["2025-02-01"],
            "order_quantity": [25],
            "warehouse": ["HOU-01"],
            "region": ["North America"],
        }
    )
    adapter = ERPAdapter("bray_erp_default")
    mapped = adapter.map_to_canonical(raw)
    assert mapped["sku_id"].iloc[0] == "BRY-01"
    assert mapped["valve_type"].iloc[0] == "Series 30"
    assert mapped["warehouse"].iloc[0] == "HOU-01"
