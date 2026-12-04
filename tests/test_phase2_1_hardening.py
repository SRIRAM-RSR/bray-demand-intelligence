"""Phase 2.1 Hardening Tests: Causal Estimator Edge Cases, Point-in-Time Controls & Bray ERP Contract."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.causal_inference.estimators import (
    run_dynamic_event_study,
    run_hac_its,
    run_panel_did,
)
from src.ingestion.erp_adapter import ERPAdapter
from src.validation.quality import validate_and_clean_to_silver


def test_hac_its_zero_effect_and_negative_effect_and_missing_obs():
    rng = np.random.default_rng(101)
    dates = pd.date_range("2018-01-01", periods=60, freq="MS")

    # 1. Zero treatment effect with AR(1) serial correlation
    u = np.zeros(60)
    for i in range(1, 60):
        u[i] = 0.6 * u[i - 1] + rng.normal(0, 1.0)
    y_zero = 100.0 + 0.3 * np.arange(60) + u
    res_zero = run_hac_its(pd.DataFrame({"date": dates, "y": y_zero}), "date", "y", dates[40], add_seasonality=False)
    assert res_zero["validation_status"] in {"NO_DETECTABLE_EFFECT", "IDENTIFICATION_FAILED"}

    # 2. Negative treatment effect (-20)
    y_neg = 100.0 + 0.2 * np.arange(60) + rng.normal(0, 0.5, 60)
    y_neg[40:] -= 20.0
    # Drop 3 random pre-period observations to test missing-observation calendar-time handling
    df_neg = pd.DataFrame({"date": dates, "y": y_neg}).drop(index=[5, 12, 22])
    res_neg = run_hac_its(df_neg, "date", "y", dates[40], add_seasonality=False)
    assert res_neg["estimated_effect"] < -15.0
    assert res_neg["p_value"] < 0.01

    # 3. Small sample returns INSUFFICIENT_DATA
    res_small = run_hac_its(pd.DataFrame({"date": dates[:8], "y": y_zero[:8]}), "date", "y", dates[5])
    assert res_small["validation_status"] == "INSUFFICIENT_DATA"


def test_panel_did_flags_invalid_parallel_trends_and_detects_anticipation():
    rng = np.random.default_rng(55)
    units = ["T1", "C1", "C2", "C3", "C4"]
    times = list(range(2015, 2025))

    # Invalid parallel trends: T1 has steeper pre-trend (+3/yr vs +1/yr)
    rows_bad = []
    for u in units:
        slope = 4.0 if u == "T1" else 1.0
        for t in times:
            rows_bad.append({"unit": u, "year": t, "y": slope * (t - 2015) + rng.normal(0, 0.1)})
    did_bad = run_panel_did(pd.DataFrame(rows_bad), "unit", "year", "y", ["T1"], 2020)
    assert did_bad["pre_trend_p_value"] < 0.05
    assert did_bad["validation_status"] == "IDENTIFICATION_FAILED"

    # Anticipation / stockpiling spike at k = -2 (2018) relative to reference k = -1 (2019)
    rows_ant = []
    for u in units:
        for t in times:
            ant = 8.0 if (u == "T1" and t == 2018) else 0.0
            eff = 12.0 if (u == "T1" and t >= 2020) else 0.0
            rows_ant.append({"unit": u, "year": t, "y": 20.0 + 1.0 * (t - 2015) + ant + eff + rng.normal(0, 0.1)})
    es = run_dynamic_event_study(pd.DataFrame(rows_ant), "unit", "year", "y", ["T1"], 2020, min_rel=-3, max_rel=2)
    assert es.loc[es["rel_time"] == -2, "coef"].iloc[0] > 5.0


def test_erp_adapter_handles_duplicates_cancellations_optional_fields_and_aggregations():
    raw_erp = pd.DataFrame(
        [
            {"sku_id": "BRY-30-06", "product_family": "Butterfly Valve", "valve_type": "Series 30", "customer_id": "CUST-1", "customer_industry": "Oil & Gas", "sales_order_date": "2025-01-06", "requested_delivery_date": "2025-02-01", "order_quantity": 10, "confirmed_quantity": 10, "warehouse": "HOU", "region": "NA", "project_id": "PRJ-1", "cancellation_status": "ACTIVE", "valve_application": "Pipeline Isolation", "mro_vs_new_project": "PROJECT"},
            {"sku_id": "BRY-30-06", "product_family": "Butterfly Valve", "valve_type": "Series 30", "customer_id": "CUST-1", "customer_industry": "Oil & Gas", "sales_order_date": "2025-01-06", "requested_delivery_date": "2025-02-01", "order_quantity": 10, "confirmed_quantity": 10, "warehouse": "HOU", "region": "NA", "project_id": "PRJ-1", "cancellation_status": "ACTIVE", "valve_application": "Pipeline Isolation", "mro_vs_new_project": "PROJECT"},  # exact duplicate
            {"sku_id": "BRY-30-06", "product_family": "Butterfly Valve", "valve_type": "Series 30", "customer_id": "CUST-2", "customer_industry": "Chemical", "sales_order_date": "2025-01-15", "requested_delivery_date": "2025-02-15", "order_quantity": 5, "confirmed_quantity": 5, "warehouse": "HOU", "region": "NA", "project_id": None, "cancellation_status": "ACTIVE", "valve_application": "Corrosive Service", "mro_vs_new_project": "MRO"},
            {"sku_id": "BRY-30-06", "product_family": "Butterfly Valve", "valve_type": "Series 30", "customer_id": "CUST-1", "customer_industry": "Oil & Gas", "sales_order_date": "2025-01-20", "requested_delivery_date": "2025-02-20", "order_quantity": -3, "confirmed_quantity": 0, "warehouse": "HOU", "region": "NA", "project_id": "PRJ-1", "cancellation_status": "CANCELLED", "valve_application": "Pipeline Isolation", "mro_vs_new_project": "PROJECT"},
        ]
    )
    adapter = ERPAdapter("bray_erp_default")
    mapped = adapter.map_to_canonical(raw_erp)
    assert "valve_application" in mapped.columns
    assert "mro_vs_new_project" in mapped.columns

    silver, report, _ = validate_and_clean_to_silver(mapped, "ERP-TEST", "v1", "bray_erp_default")
    assert report.dropped_duplicate_rows == 1
    assert report.cancelled_or_negative_rows == 1
    assert len(silver) == 3

    weekly = adapter.aggregate_demand(silver, freq="W", group_cols=["sku_id", "region"])
    monthly = adapter.aggregate_demand(silver, freq="M", group_cols=["sku_id", "customer_id"])
    assert weekly["net_demand_quantity"].sum() == 15.0
    assert len(monthly) == 2
