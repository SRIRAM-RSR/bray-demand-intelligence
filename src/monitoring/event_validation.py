"""Event Outcome Validation & Event Prediction Register."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

from src.event_impact.impact_analyzer import analyze_historical_event_impact
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def build_event_prediction_register(
    events_df: pd.DataFrame,
    weekly_demand: pd.DataFrame,
    events_dir: Path,
) -> pd.DataFrame:
    """Evaluate documented events against observed post-event demand to populate the Register."""
    rows: list[dict] = []
    if events_df.empty:
        return pd.DataFrame()

    # Focus on top 12 high/medium impact events within dataset date bounds
    min_dt = pd.to_datetime(weekly_demand["week_start"].min())
    max_dt = pd.to_datetime(weekly_demand["week_start"].max())

    candidates = events_df.copy()
    candidates["occ_dt"] = pd.to_datetime(candidates["occurrence_date"])
    candidates = candidates.sort_values(["potential_impact", "occ_dt"], ascending=[True, False]).head(12)

    for _, ev in candidates.iterrows():
        occ_dt = ev["occ_dt"]
        expected_dir = ev.get("event_direction", "MIXED")
        # Expected directional prior for validation
        pred_pct = 5.0 if expected_dir == "POSITIVE" else (-5.0 if expected_dir == "NEGATIVE" else 0.0)

        if occ_dt < min_dt + pd.Timedelta(weeks=4) or occ_dt > max_dt - pd.Timedelta(weeks=4):
            rows.append(
                {
                    "event_id": ev["event_id"],
                    "event_title": ev["event_title"],
                    "event_date": str(occ_dt.date()),
                    "event_category": ev["event_category"],
                    "geography": ev["geography"],
                    "status": "PENDING_OBSERVATION",
                    "predicted_direction": expected_dir,
                    "predicted_impact_pct": pred_pct,
                    "actual_deviation_pct": np.nan,
                    "actual_direction": "PENDING",
                    "direction_match": None,
                    "impact_estimation_error_pp": np.nan,
                    "its_p_value": np.nan,
                    "confidence_score": float(ev.get("confidence_score", 0.5)),
                }
            )
            continue

        res = analyze_historical_event_impact(weekly_demand, occ_dt, window_weeks=6)
        if not res.get("sufficient_data"):
            continue

        actual_pct = float(res["pct_deviation"])
        actual_dir = "POSITIVE" if actual_pct > 1.0 else ("NEGATIVE" if actual_pct < -1.0 else "NEUTRAL")
        dir_match = (expected_dir == actual_dir) if expected_dir in {"POSITIVE", "NEGATIVE"} else None
        est_err = abs(actual_pct - pred_pct)

        rows.append(
            {
                "event_id": ev["event_id"],
                "event_title": ev["event_title"],
                "event_date": str(occ_dt.date()),
                "event_category": ev["event_category"],
                "geography": ev["geography"],
                "status": "COMPLETED",
                "predicted_direction": expected_dir,
                "predicted_impact_pct": pred_pct,
                "actual_deviation_pct": round(actual_pct, 2),
                "actual_direction": actual_dir,
                "direction_match": dir_match,
                "impact_estimation_error_pp": round(est_err, 2),
                "its_p_value": round(float(res["its_p_value"]), 4),
                "confidence_score": float(ev.get("confidence_score", 0.5)),
            }
        )

    reg_df = pd.DataFrame(rows)
    out_path = events_dir / "event_prediction_register.parquet"
    reg_df.to_parquet(out_path, index=False)
    logger.info("Built Event Prediction Register (%d events) at %s", len(reg_df), out_path)
    return reg_df
