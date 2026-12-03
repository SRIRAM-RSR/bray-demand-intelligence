"""Historical Demand Analysis, SBC Classification & Anomaly Detection."""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def classify_sbc(adi: float, cv2: float, adi_threshold: float = 1.32, cv2_threshold: float = 0.49) -> str:
    """Syntetos-Boylan-Croston (SBC) demand pattern classification."""
    if adi < adi_threshold and cv2 < cv2_threshold:
        return "Smooth"
    if adi < adi_threshold and cv2 >= cv2_threshold:
        return "Erratic"
    if adi >= adi_threshold and cv2 < cv2_threshold:
        return "Intermittent"
    return "Lumpy"


def compute_sku_demand_profiles(
    weekly_df: pd.DataFrame,
    sku_meta: pd.DataFrame | None = None,
    adi_threshold: float = 1.32,
    cv2_threshold: float = 0.49,
    min_history_weeks: int = 12,
) -> pd.DataFrame:
    """Compute comprehensive SKU-level demand profiles, SBC classes, trend, and seasonality."""
    records: list[dict] = []

    for sku_id, grp in weekly_df.groupby("sku_id", sort=False):
        grp = grp.sort_values("week_start")
        y = grp["demand"].to_numpy(dtype=float)
        n = len(y)
        nz = y[y > 0]
        n_nz = len(nz)

        avg_demand = float(np.mean(y)) if n > 0 else 0.0
        total_demand = float(np.sum(y))
        zero_pct = float((n - n_nz) / n) if n > 0 else 1.0
        demand_freq = float(n_nz / n) if n > 0 else 0.0

        adi = float(n / n_nz) if n_nz > 0 else float(n)
        avg_nz = float(np.mean(nz)) if n_nz > 0 else 0.0
        std_nz = float(np.std(nz, ddof=1)) if n_nz > 1 else 0.0
        cv2 = float((std_nz / avg_nz) ** 2) if (n_nz > 1 and avg_nz > 0) else 0.0

        sbc_class = classify_sbc(adi, cv2, adi_threshold, cv2_threshold)

        # Linear trend slope normalized by mean demand
        if n >= 4 and avg_demand > 0:
            x = np.arange(n, dtype=float)
            slope = float(np.polyfit(x, y, 1)[0])
            rel_slope = slope / avg_demand
            if rel_slope > 0.01:
                trend_dir = "INCREASING"
            elif rel_slope < -0.01:
                trend_dir = "DECREASING"
            else:
                trend_dir = "FLAT"
        else:
            slope = 0.0
            trend_dir = "FLAT"

        # Seasonality indicator (quarterly/annual autocorrelation proxy)
        seasonality_strength = 0.0
        if n >= 26 and np.std(y) > 0:
            lag = 52 if n >= 60 else 13
            s1, s2 = y[:-lag], y[lag:]
            if np.std(s1) > 0 and np.std(s2) > 0:
                corr = float(np.corrcoef(s1, s2)[0, 1])
                seasonality_strength = max(0.0, corr) if not np.isnan(corr) else 0.0

        records.append(
            {
                "sku_id": sku_id,
                "first_observed": grp["week_start"].min(),
                "last_observed": grp["week_start"].max(),
                "observed_weeks": n,
                "non_zero_weeks": n_nz,
                "total_demand": total_demand,
                "avg_demand": avg_demand,
                "demand_std": float(np.std(y, ddof=1)) if n > 1 else 0.0,
                "demand_frequency": demand_freq,
                "avg_nonzero_demand": avg_nz,
                "zero_demand_pct": zero_pct,
                "adi": adi,
                "cv2": cv2,
                "sbc_class": sbc_class,
                "trend_slope": slope,
                "trend_direction": trend_dir,
                "seasonality_strength": seasonality_strength,
                "is_forecast_eligible": bool(n >= min_history_weeks and n_nz >= 3 and total_demand > 0),
            }
        )

    profiles = pd.DataFrame(records)
    if sku_meta is not None and not sku_meta.empty:
        profiles = profiles.merge(
            sku_meta[["sku_id", "product_family", "primary_country", "median_unit_price", "distinct_customers"]],
            on="sku_id",
            how="left",
        )

    logger.info(
        "Computed demand profiles for %d SKUs | Eligible: %d | SBC breakdown: %s",
        len(profiles),
        int(profiles["is_forecast_eligible"].sum()),
        profiles["sbc_class"].value_counts().to_dict(),
    )
    return profiles


def detect_demand_anomalies(weekly_df: pd.DataFrame, z_threshold: float = 2.5) -> pd.DataFrame:
    """Detect statistically significant weekly demand spikes/drops using leakage-free rolling baselines."""
    df = weekly_df.sort_values(["sku_id", "week_start"]).copy()
    # Shifted 8-week rolling mean & std so current week is never leaked into its own baseline
    grp = df.groupby("sku_id")["demand"]
    df["rolling_mean_8w"] = grp.transform(lambda s: s.shift(1).rolling(8, min_periods=4).mean())
    df["rolling_std_8w"] = grp.transform(lambda s: s.shift(1).rolling(8, min_periods=4).std()).fillna(0.0)

    denom = df["rolling_std_8w"].where(df["rolling_std_8w"] > 1e-6, df["rolling_mean_8w"] * 0.25 + 1.0)
    df["z_score"] = (df["demand"] - df["rolling_mean_8w"]) / denom
    anomalies = df[df["rolling_mean_8w"].notna() & (df["z_score"].abs() >= z_threshold)].copy()
    anomalies["anomaly_type"] = np.where(anomalies["z_score"] > 0, "SPIKE", "DROP")
    anomalies["abs_deviation"] = anomalies["demand"] - anomalies["rolling_mean_8w"]
    anomalies["pct_deviation"] = np.where(
        anomalies["rolling_mean_8w"] > 0,
        (anomalies["abs_deviation"] / anomalies["rolling_mean_8w"]) * 100.0,
        np.nan,
    )
    logger.info("Detected %d SKU-week demand anomalies (|z| >= %.1f)", len(anomalies), z_threshold)
    return anomalies[
        [
            "sku_id",
            "week_start",
            "demand",
            "rolling_mean_8w",
            "z_score",
            "anomaly_type",
            "abs_deviation",
            "pct_deviation",
        ]
    ]
