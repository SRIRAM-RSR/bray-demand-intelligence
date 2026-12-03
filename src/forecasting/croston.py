"""Croston-SBA (Syntetos-Boylan Approximation) for intermittent and lumpy demand."""

from __future__ import annotations

import numpy as np
import pandas as pd


def _croston_sba_point(y: np.ndarray, alpha: float = 0.1) -> float:
    """Compute one-step Croston-SBA rate forecast for a 1D non-negative series."""
    nz_idx = np.where(y > 0)[0]
    if len(nz_idx) == 0:
        return 0.0
    if len(nz_idx) == 1:
        return float(y[nz_idx[0]]) / max(len(y), 1)

    z = float(y[nz_idx[0]])
    p = float(nz_idx[0] + 1)
    q = 1
    for i in range(nz_idx[0] + 1, len(y)):
        if y[i] > 0:
            z = alpha * float(y[i]) + (1.0 - alpha) * z
            p = alpha * float(q) + (1.0 - alpha) * p
            q = 1
        else:
            q += 1

    if p <= 0:
        return 0.0
    # Syntetos-Boylan bias-correction factor: (1 - alpha / 2)
    return max(0.0, (1.0 - alpha / 2.0) * (z / p))


def forecast_croston_sba(
    context_df: pd.DataFrame,
    horizon: int = 4,
    alpha: float = 0.1,
    freq: str = "W-MON",
) -> pd.DataFrame:
    """Generate Croston-SBA forecasts per SKU."""
    rows: list[dict] = []
    for sku_id, grp in context_df.groupby("sku_id", sort=False):
        grp = grp.sort_values("week_start")
        y = grp["demand"].to_numpy(dtype=float)
        point = _croston_sba_point(y, alpha=alpha)
        std = float(np.std(y, ddof=1)) if len(y) > 1 else 0.0
        last_dt = pd.to_datetime(grp["week_start"].max())
        future_dates = pd.date_range(last_dt + pd.tseries.frequencies.to_offset(freq), periods=horizon, freq=freq)

        for step_idx, dt in enumerate(future_dates, start=1):
            spread = 1.2816 * std
            rows.append(
                {
                    "sku_id": sku_id,
                    "week_start": dt,
                    "horizon_step": step_idx,
                    "model_name": "CrostonSBA",
                    "forecast_p50": max(0.0, point),
                    "forecast_p10": max(0.0, point - spread),
                    "forecast_p90": max(0.0, point + spread),
                }
            )
    return pd.DataFrame(rows)
