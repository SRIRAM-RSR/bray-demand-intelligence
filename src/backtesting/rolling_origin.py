"""Chronological Rolling-Origin Backtesting Engine."""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from src.forecasting.chronos2 import forecast_chronos2
from src.forecasting.croston import forecast_croston_sba
from src.forecasting.lightgbm_challenger import forecast_lightgbm_global
from src.forecasting.moving_average import forecast_moving_average, forecast_seasonal_naive
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def run_rolling_origin_backtest(
    weekly_df: pd.DataFrame,
    eligible_skus: list[str],
    n_origins: int = 3,
    horizon: int = 4,
    step_size: int = 4,
    min_train_weeks: int = 26,
    chronos_model_id: str = "amazon/chronos-2",
    chronos_device: str = "auto",
    chronos_batch_size: int = 64,
    chronos_chunk_size: int = 250,
    context_length: int = 104,
    checkpoint_dir: Path | None = None,
) -> pd.DataFrame:
    """Run strictly chronological rolling-origin evaluation across all models."""
    df = weekly_df[weekly_df["sku_id"].isin(eligible_skus)].copy()
    df["week_start"] = pd.to_datetime(df["week_start"])
    df = df.sort_values(["sku_id", "week_start"])

    all_weeks = sorted(df["week_start"].unique())
    if len(all_weeks) < min_train_weeks + horizon:
        raise ValueError("Not enough historical weeks for rolling-origin backtesting.")

    # Define cutoff weeks chronologically from the end of the dataset
    origins: list[pd.Timestamp] = []
    for k in range(n_origins):
        cutoff_idx = len(all_weeks) - horizon - (k * step_size) - 1
        if cutoff_idx >= min_train_weeks - 1:
            origins.append(pd.Timestamp(all_weeks[cutoff_idx]))
    origins = sorted(origins)

    logger.info("Running rolling-origin backtest across %d origins: %s", len(origins), [str(o.date()) for o in origins])

    eval_frames: list[pd.DataFrame] = []

    for fold_idx, cutoff_dt in enumerate(origins, start=1):
        train_df = df[df["week_start"] <= cutoff_dt].copy()
        # Keep only SKUs that have >= min_train_weeks before cutoff
        counts = train_df.groupby("sku_id")["week_start"].count()
        fold_skus = counts[counts >= min_train_weeks].index.tolist()
        train_df = train_df[train_df["sku_id"].isin(fold_skus)].copy()

        test_end_dt = cutoff_dt + pd.Timedelta(weeks=horizon)
        actual_df = df[(df["sku_id"].isin(fold_skus)) & (df["week_start"] > cutoff_dt) & (df["week_start"] <= test_end_dt)].copy()
        actual_df = actual_df.rename(columns={"demand": "actual"})[["sku_id", "week_start", "actual"]]

        # Compute in-sample naive MAE per SKU for MASE
        naive_mae_df = (
            train_df.sort_values(["sku_id", "week_start"])
            .groupby("sku_id")["demand"]
            .apply(lambda s: float(np.mean(np.abs(np.diff(s.to_numpy(dtype=float))))) if len(s) > 1 else 1.0)
            .reset_index(name="naive_mae")
        )

        # Run all models on train_df
        ma_preds = forecast_moving_average(train_df, horizon=horizon, window=4)
        sn_preds = forecast_seasonal_naive(train_df, horizon=horizon, season_length=52)
        cr_preds = forecast_croston_sba(train_df, horizon=horizon, alpha=0.1)
        lgb_preds = forecast_lightgbm_global(train_df, horizon=horizon)
        ch_preds, _ = forecast_chronos2(
            train_df,
            horizon=horizon,
            context_length=context_length,
            model_id=chronos_model_id,
            device_pref=chronos_device,
            batch_size=chronos_batch_size,
            chunk_size=chronos_chunk_size,
            checkpoint_dir=checkpoint_dir,
            run_tag=f"backtest_fold_{fold_idx}",
        )

        fold_preds = pd.concat([ma_preds, sn_preds, cr_preds, lgb_preds, ch_preds], ignore_index=True)
        fold_eval = fold_preds.merge(actual_df, on=["sku_id", "week_start"], how="inner")
        fold_eval = fold_eval.merge(naive_mae_df, on="sku_id", how="left")
        fold_eval["fold"] = fold_idx
        fold_eval["cutoff_date"] = cutoff_dt
        eval_frames.append(fold_eval)
        logger.info("Backtest fold %d/%d complete (%d eval rows)", fold_idx, len(origins), len(fold_eval))

    return pd.concat(eval_frames, ignore_index=True) if eval_frames else pd.DataFrame()
