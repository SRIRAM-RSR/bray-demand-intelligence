"""Tests for leakage-free feature engineering, baselines, and evaluation metrics."""

from __future__ import annotations

import pandas as pd

from src.evaluation.metrics import compute_portfolio_metrics
from src.features.feature_store import build_leakage_free_features
from src.forecasting.croston import forecast_croston_sba
from src.forecasting.moving_average import forecast_moving_average


def test_feature_store_is_strictly_leakage_free():
    dates = pd.date_range("2024-01-01", periods=10, freq="W-MON")
    df1 = pd.DataFrame({"sku_id": ["A"] * 10, "week_start": dates, "demand": [10.0] * 10})
    df2 = df1.copy()
    # Inject massive spike at the final week (index 9)
    df2.loc[9, "demand"] = 99999.0

    f1 = build_leakage_free_features(df1)
    f2 = build_leakage_free_features(df2)

    # All features at index 0..9 MUST be identical because index 9's demand is only shifted into t+1
    feature_cols = [c for c in f1.columns if c.startswith("lag_") or c.startswith("roll_")]
    pd.testing.assert_frame_equal(f1[feature_cols], f2[feature_cols])


def test_baselines_and_metrics():
    dates = pd.date_range("2024-01-01", periods=12, freq="W-MON")
    ctx = pd.DataFrame({"sku_id": ["S1"] * 12, "week_start": dates, "demand": [10, 0, 12, 0, 8, 0, 10, 0, 12, 0, 10, 0]})

    ma = forecast_moving_average(ctx, horizon=4, window=4)
    cr = forecast_croston_sba(ctx, horizon=4, alpha=0.1)
    assert len(ma) == 4
    assert len(cr) == 4
    assert (ma["forecast_p50"] >= 0).all()
    assert (cr["forecast_p50"] >= 0).all()

    eval_df = pd.DataFrame({"actual": [10.0, 20.0, 30.0], "forecast_p50": [12.0, 18.0, 30.0]})
    m = compute_portfolio_metrics(eval_df)
    assert abs(m["wape"] - (4.0 / 60.0)) < 1e-6
    assert abs(m["bias"] - 0.0) < 1e-6
