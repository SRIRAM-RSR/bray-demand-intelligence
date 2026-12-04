"""Engine B — Demand-to-Event Discovery.

Starts with an observed historical demand movement / anomaly, estimates timing,
magnitude, and persistence, searches backward across industry-appropriate lag windows,
and generates multiple competing hypotheses (never declaring the closest event the cause).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from src.knowledge_graph.valve_kg import query_kg


def discover_competing_explanations(
    series_df: pd.DataFrame,
    date_col: str,
    value_col: str,
    events_df: pd.DataFrame,
    target_date: str | pd.Timestamp | None = None,
    lookback_days_min: int = 0,
    lookback_days_max: int = 365,
    series_label: str = "Selected Series",
) -> dict:
    """Detect significant demand movements and rank competing external explanations."""
    df = series_df[[date_col, value_col]].dropna().copy()
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.sort_values(date_col).reset_index(drop=True)

    if len(df) < 8:
        return {"sufficient_data": False, "reason": "Fewer than 8 observations."}

    # Compute rolling baseline (shifted by 1 to avoid look-ahead)
    df["roll_mean"] = df[value_col].shift(1).rolling(6, min_periods=3).mean()
    df["roll_std"] = df[value_col].shift(1).rolling(6, min_periods=3).std().fillna(0.0)
    denom = df["roll_std"].where(df["roll_std"] > 1e-6, df["roll_mean"].abs() * 0.1 + 1.0)
    df["z_score"] = (df[value_col] - df["roll_mean"]) / denom

    if target_date is not None:
        t_dt = pd.to_datetime(target_date)
        idx = (df[date_col] - t_dt).abs().idxmin()
    else:
        valid_z = df["z_score"].dropna()
        idx = int(valid_z.abs().idxmax()) if not valid_z.empty else len(df) - 1

    obs_row = df.loc[idx]
    obs_dt = pd.Timestamp(obs_row[date_col])
    obs_val = float(obs_row[value_col])
    base_val = float(obs_row["roll_mean"]) if pd.notna(obs_row["roll_mean"]) else float(df[value_col].mean())
    pct_change = ((obs_val - base_val) / base_val * 100.0) if base_val != 0 else np.nan
    z_val = float(obs_row["z_score"]) if pd.notna(obs_row["z_score"]) else 0.0

    # Persistence: how many of the next 3 periods remain >1 SD in the same direction
    post_slice = df.iloc[idx : min(idx + 4, len(df))]
    direction_sign = 1 if obs_val >= base_val else -1
    persistent_periods = int(((post_slice["z_score"] * direction_sign) >= 1.0).sum()) if "z_score" in post_slice else 1

    # Backward search in events_df within [obs_dt - lookback_days_max, obs_dt - lookback_days_min]
    competing: list[dict] = []
    if not events_df.empty:
        ev = events_df.copy()
        ev["occ_dt"] = pd.to_datetime(ev["occurrence_date"], errors="coerce")
        win_start = obs_dt - pd.Timedelta(days=lookback_days_max)
        win_end = obs_dt - pd.Timedelta(days=lookback_days_min)
        cand = ev[(ev["occ_dt"] >= win_start) & (ev["occ_dt"] <= win_end)].copy()
        cand["lag_days"] = (obs_dt - cand["occ_dt"]).dt.days
        cand = cand.sort_values("lag_days", ascending=True)

        for _, row in cand.head(8).iterrows():
            competing.append(
                {
                    "event_id": row.get("event_id"),
                    "event_title": row.get("event_title"),
                    "event_category": row.get("event_category"),
                    "event_date": str(row["occ_dt"].date()),
                    "lag_days_before_movement": int(row["lag_days"]),
                    "geography": row.get("geography"),
                    "event_direction": row.get("event_direction"),
                    "source_url": row.get("source_url"),
                    "hypothesis_status": "ASSOCIATION_ONLY",
                }
            )

    # Always include non-event competing explanations (seasonality, baseline trend, concurrent factors)
    structural_alternatives = [
        "Seasonal / calendar cycle (e.g., Q4 budget flush or annual plant turnaround)",
        "Mean reversion following prior period backlog clearance or order batching",
        "Unobserved customer-specific project milestone or concurrent macro factor",
    ]

    return {
        "sufficient_data": True,
        "series_label": series_label,
        "movement_date": str(obs_dt.date()),
        "observed_value": round(obs_val, 3),
        "prior_rolling_baseline": round(base_val, 3),
        "pct_change_vs_baseline": round(float(pct_change), 2) if pd.notna(pct_change) else None,
        "z_score": round(z_val, 2),
        "persistence_periods": persistent_periods,
        "lookback_window_days": f"{lookback_days_min} to {lookback_days_max}",
        "competing_external_events": competing,
        "alternative_non_event_explanations": structural_alternatives,
        "validation_status": "ASSOCIATION_ONLY" if competing else "INSUFFICIENT_DATA",
        "caution": "Temporal precedence does not establish causality; evaluate competing hypotheses with ITS/DiD/LP.",
    }
