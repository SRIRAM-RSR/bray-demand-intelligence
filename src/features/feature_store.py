"""Leakage-free Time-Series Feature Store."""

from __future__ import annotations

import pandas as pd

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def build_leakage_free_features(weekly_df: pd.DataFrame) -> pd.DataFrame:
    """Build strictly causal lag and shifted rolling features per SKU.

    All rolling statistics are computed on demand.shift(1) so target values at time t
    never leak into features at time t.
    """
    df = weekly_df.sort_values(["sku_id", "week_start"]).copy()
    grp = df.groupby("sku_id")["demand"]

    for lag in [1, 2, 4, 8, 13, 26, 52]:
        df[f"lag_{lag}"] = grp.shift(lag)

    for win in [4, 8, 13]:
        df[f"roll_mean_{win}w"] = grp.transform(lambda s, w=win: s.shift(1).rolling(w, min_periods=1).mean())
        df[f"roll_std_{win}w"] = grp.transform(lambda s, w=win: s.shift(1).rolling(w, min_periods=2).std()).fillna(0.0)

    dt = pd.to_datetime(df["week_start"])
    df["week_of_year"] = dt.dt.isocalendar().week.astype(int)
    df["month"] = dt.dt.month
    df["quarter"] = dt.dt.quarter
    df["year"] = dt.dt.year

    logger.info("Built leakage-free feature matrix (%d rows, %d cols)", len(df), len(df.columns))
    return df
