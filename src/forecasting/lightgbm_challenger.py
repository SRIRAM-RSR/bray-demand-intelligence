"""LightGBM global challenger model using strictly leakage-free time-series features."""

from __future__ import annotations

import numpy as np
import pandas as pd
import lightgbm as lgb

from src.features.feature_store import build_leakage_free_features
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)

FEATURE_COLS = [
    "lag_1",
    "lag_2",
    "lag_4",
    "lag_8",
    "lag_13",
    "lag_26",
    "lag_52",
    "roll_mean_4w",
    "roll_std_4w",
    "roll_mean_8w",
    "roll_std_8w",
    "roll_mean_13w",
    "roll_std_13w",
    "week_of_year",
    "month",
    "quarter",
    "sku_code_enc",
]


def forecast_lightgbm_global(
    context_df: pd.DataFrame,
    horizon: int = 4,
    freq: str = "W-MON",
) -> pd.DataFrame:
    """Train a global LightGBM regressor on causal lags and generate recursive forecasts."""
    feat_df = build_leakage_free_features(context_df)
    sku_cats = feat_df["sku_id"].astype("category")
    feat_df["sku_code_enc"] = sku_cats.cat.codes
    sku_to_code = dict(zip(feat_df["sku_id"], feat_df["sku_code_enc"]))

    train_df = feat_df.dropna(subset=["lag_1"]).copy()
    if len(train_df) < 50:
        logger.warning("Insufficient training rows (%d) for LightGBM; returning zeros.", len(train_df))
        return pd.DataFrame()

    X_train = train_df[FEATURE_COLS]
    y_train = train_df["demand"].clip(lower=0.0)

    model = lgb.LGBMRegressor(
        n_estimators=200,
        learning_rate=0.05,
        num_leaves=31,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,
        verbose=-1,
    )
    model.fit(X_train, y_train)

    # Residual std for approximate prediction intervals
    train_preds = np.clip(model.predict(X_train), 0.0, None)
    resid_std = float(np.std(y_train - train_preds))

    # Recursive multi-step forecast per SKU
    history_map: dict[str, list[float]] = {}
    last_dates: dict[str, pd.Timestamp] = {}
    for sku_id, grp in context_df.sort_values(["sku_id", "week_start"]).groupby("sku_id", sort=False):
        history_map[sku_id] = grp["demand"].astype(float).tolist()
        last_dates[sku_id] = pd.to_datetime(grp["week_start"].max())

    rows: list[dict] = []
    skus = list(history_map.keys())
    global_max_dt = max(last_dates.values())

    for step_idx in range(1, horizon + 1):
        step_rows = []
        for sku_id in skus:
            hist = history_map[sku_id]
            dt = last_dates[sku_id] + pd.tseries.frequencies.to_offset(freq) * step_idx

            def _lag(k: int) -> float:
                return float(hist[-k]) if len(hist) >= k else np.nan

            def _roll_mean(w: int) -> float:
                seg = hist[-w:] if len(hist) >= 1 else [0.0]
                return float(np.mean(seg))

            def _roll_std(w: int) -> float:
                seg = hist[-w:] if len(hist) >= 2 else []
                return float(np.std(seg, ddof=1)) if len(seg) >= 2 else 0.0

            step_rows.append(
                {
                    "sku_id": sku_id,
                    "week_start": dt,
                    "lag_1": _lag(1),
                    "lag_2": _lag(2),
                    "lag_4": _lag(4),
                    "lag_8": _lag(8),
                    "lag_13": _lag(13),
                    "lag_26": _lag(26),
                    "lag_52": _lag(52),
                    "roll_mean_4w": _roll_mean(4),
                    "roll_std_4w": _roll_std(4),
                    "roll_mean_8w": _roll_mean(8),
                    "roll_std_8w": _roll_std(8),
                    "roll_mean_13w": _roll_mean(13),
                    "roll_std_13w": _roll_std(13),
                    "week_of_year": int(dt.isocalendar().week),
                    "month": int(dt.month),
                    "quarter": int(dt.quarter),
                    "sku_code_enc": sku_to_code.get(sku_id, -1),
                }
            )
        step_df = pd.DataFrame(step_rows)
        preds = np.clip(model.predict(step_df[FEATURE_COLS]), 0.0, None)
        for sku_id, dt, pred in zip(step_df["sku_id"], step_df["week_start"], preds):
            val = float(pred)
            history_map[sku_id].append(val)
            spread = 1.2816 * resid_std * np.sqrt(step_idx) * 0.5
            rows.append(
                {
                    "sku_id": sku_id,
                    "week_start": dt,
                    "horizon_step": step_idx,
                    "model_name": "LightGBM",
                    "forecast_p50": val,
                    "forecast_p10": max(0.0, val - spread),
                    "forecast_p90": max(0.0, val + spread),
                }
            )

    logger.info("Generated LightGBM challenger forecasts for %d SKUs (horizon=%d)", len(skus), horizon)
    return pd.DataFrame(rows)
