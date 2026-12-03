"""Moving Average and Seasonal Naive baseline forecasters."""

from __future__ import annotations

import numpy as np
import pandas as pd


def forecast_moving_average(
    context_df: pd.DataFrame,
    horizon: int = 4,
    window: int = 4,
    freq: str = "W-MON",
) -> pd.DataFrame:
    """Generate flat Moving Average forecasts and empirical intervals per SKU."""
    rows: list[dict] = []
    for sku_id, grp in context_df.groupby("sku_id", sort=False):
        grp = grp.sort_values("week_start")
        y = grp["demand"].to_numpy(dtype=float)
        tail = y[-window:] if len(y) >= window else y
        point = float(np.mean(tail)) if len(tail) > 0 else 0.0
        std = float(np.std(y[-min(len(y), 12):], ddof=1)) if len(y) > 1 else 0.0
        last_dt = pd.to_datetime(grp["week_start"].max())
        future_dates = pd.date_range(last_dt + pd.tseries.frequencies.to_offset(freq), periods=horizon, freq=freq)

        for step_idx, dt in enumerate(future_dates, start=1):
            spread = 1.2816 * std * np.sqrt(step_idx)
            rows.append(
                {
                    "sku_id": sku_id,
                    "week_start": dt,
                    "horizon_step": step_idx,
                    "model_name": "MovingAverage",
                    "forecast_p50": max(0.0, point),
                    "forecast_p10": max(0.0, point - spread),
                    "forecast_p90": max(0.0, point + spread),
                }
            )
    return pd.DataFrame(rows)


def forecast_seasonal_naive(
    context_df: pd.DataFrame,
    horizon: int = 4,
    season_length: int = 52,
    freq: str = "W-MON",
) -> pd.DataFrame:
    """Generate Seasonal Naive forecasts (using lag season_length, falling back to last value)."""
    rows: list[dict] = []
    for sku_id, grp in context_df.groupby("sku_id", sort=False):
        grp = grp.sort_values("week_start")
        y = grp["demand"].to_numpy(dtype=float)
        last_dt = pd.to_datetime(grp["week_start"].max())
        future_dates = pd.date_range(last_dt + pd.tseries.frequencies.to_offset(freq), periods=horizon, freq=freq)

        for step_idx, dt in enumerate(future_dates, start=1):
            if len(y) >= season_length:
                val = float(y[-season_length + (step_idx - 1) % season_length])
            elif len(y) > 0:
                val = float(y[-1])
            else:
                val = 0.0
            rows.append(
                {
                    "sku_id": sku_id,
                    "week_start": dt,
                    "horizon_step": step_idx,
                    "model_name": "SeasonalNaive",
                    "forecast_p50": max(0.0, val),
                    "forecast_p10": max(0.0, val * 0.7),
                    "forecast_p90": max(0.0, val * 1.3),
                }
            )
    return pd.DataFrame(rows)
