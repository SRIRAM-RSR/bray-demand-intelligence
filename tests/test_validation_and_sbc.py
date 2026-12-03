"""Unit tests for data-quality validation and SBC demand classification."""

from __future__ import annotations

import pandas as pd

from src.demand_analysis.analyzer import classify_sbc, compute_sku_demand_profiles
from src.validation.quality import validate_and_clean_to_silver


def test_sbc_classification_quadrants():
    assert classify_sbc(1.10, 0.25) == "Smooth"
    assert classify_sbc(1.10, 0.80) == "Erratic"
    assert classify_sbc(1.80, 0.25) == "Intermittent"
    assert classify_sbc(1.80, 0.80) == "Lumpy"


def test_silver_validation_handles_cancellations_duplicates_and_bad_rows():
    raw = pd.DataFrame(
        [
            {"sku_id": "VLV-100", "product_id": "VLV-100", "product_family": "Ball Valve", "order_date": "2024-01-05", "order_quantity": 10, "unit_price": 50.0, "country": "USA", "customer_id": "C1", "invoice_id": "1001", "data_source": "test"},
            {"sku_id": "VLV-100", "product_id": "VLV-100", "product_family": "Ball Valve", "order_date": "2024-01-05", "order_quantity": 10, "unit_price": 50.0, "country": "USA", "customer_id": "C1", "invoice_id": "1001", "data_source": "test"},  # duplicate
            {"sku_id": "VLV-100", "product_id": "VLV-100", "product_family": "Ball Valve", "order_date": "2024-01-06", "order_quantity": -3, "unit_price": 50.0, "country": "USA", "customer_id": "C1", "invoice_id": "C1002", "data_source": "test"},  # cancellation
            {"sku_id": "", "product_id": "", "product_family": "Bad", "order_date": "2024-01-06", "order_quantity": 5, "unit_price": 10.0, "country": "USA", "customer_id": "C2", "invoice_id": "1003", "data_source": "test"},  # missing sku
            {"sku_id": "VLV-200", "product_id": "VLV-200", "product_family": "Gate Valve", "order_date": "not-a-date", "order_quantity": 5, "unit_price": 10.0, "country": "USA", "customer_id": "C2", "invoice_id": "1004", "data_source": "test"},  # invalid date
        ]
    )

    silver, report, failed = validate_and_clean_to_silver(
        raw, run_id="TEST-RUN", dataset_version="v1", data_source="test", cancellation_policy="net_demand_non_negative"
    )
    assert report.dropped_missing_sku == 1
    assert report.dropped_invalid_date == 1
    assert report.dropped_duplicate_rows == 1
    assert report.cancelled_or_negative_rows == 1
    assert len(silver) == 2
    assert len(failed) == 2
    assert set(silver["cancellation_status"]) == {"ACTIVE", "CANCELLED"}
    assert silver.loc[silver["cancellation_status"] == "CANCELLED", "net_demand_quantity"].iloc[0] == 0.0


def test_demand_profiles_output_columns():
    dates = pd.date_range("2024-01-01", periods=16, freq="W-MON")
    weekly = pd.DataFrame({"sku_id": ["S1"] * 16, "week_start": dates, "demand": [10.0] * 16})
    profiles = compute_sku_demand_profiles(weekly, min_history_weeks=12)
    assert len(profiles) == 1
    assert profiles.iloc[0]["sbc_class"] == "Smooth"
    assert bool(profiles.iloc[0]["is_forecast_eligible"]) is True
