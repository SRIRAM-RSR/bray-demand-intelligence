"""Event Outcome Validation & Event Prediction Register."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

from src.event_impact.impact_analyzer import analyze_historical_event_impact
from src.causal_inference.estimators import run_hac_its
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def build_event_prediction_register(
    events_df: pd.DataFrame,
    weekly_demand: pd.DataFrame,
    events_dir: Path,
) -> pd.DataFrame:
    """Evaluate documented events against observed post-event demand to populate the Extended Register."""
    rows: list[dict] = []
    if events_df.empty:
        return pd.DataFrame()

    min_dt = pd.to_datetime(weekly_demand["week_start"].min())
    max_dt = pd.to_datetime(weekly_demand["week_start"].max())

    candidates = events_df.copy()
    candidates["occ_dt"] = pd.to_datetime(candidates["occurrence_date"])
    candidates = candidates.sort_values(["potential_impact", "occ_dt"], ascending=[True, False]).head(12)
    port_weekly = weekly_demand.groupby("week_start", as_index=False)["demand"].sum().sort_values("week_start")
    created_ts = datetime.now(timezone.utc).isoformat()

    for idx, (_, ev) in enumerate(candidates.iterrows(), start=1):
        occ_dt = ev["occ_dt"]
        expected_dir = ev.get("event_direction", "MIXED")
        pred_pct = 5.0 if expected_dir == "POSITIVE" else (-5.0 if expected_dir == "NEGATIVE" else 0.0)
        hyp_id = f"HYP-REG-{idx:03d}"

        base_meta = {
            "hypothesis_id": hyp_id,
            "research_evidence_id": "HYP-001/003/005",
            "event_id": ev["event_id"],
            "event_title": ev["event_title"],
            "event_date": str(occ_dt.date()),
            "event_category": ev["event_category"],
            "geography": ev["geography"],
            "target_industry": ", ".join(ev.get("affected_industries", [])) if isinstance(ev.get("affected_industries"), (list, tuple)) else str(ev.get("affected_industries", "")),
            "target_application": "Benchmark Retail/Wholesale Proxy (Non-Valve)",
            "potential_valve_family": "N/A (Benchmark Proxy)",
            "proposed_mechanism": ev.get("event_description", ""),
            "expected_lag": "0-8 weeks",
            "prediction_created_at": created_ts,
            "info_available_at_prediction": f"Event published {ev.get('publication_date', occ_dt.date())}; prior demand up to {occ_dt.date()}",
        }

        if occ_dt < min_dt + pd.Timedelta(weeks=4) or occ_dt > max_dt - pd.Timedelta(weeks=4):
            rows.append(
                {
                    **base_meta,
                    "status": "PENDING_OBSERVATION",
                    "predicted_direction": expected_dir,
                    "predicted_impact_pct": pred_pct,
                    "actual_deviation_pct": np.nan,
                    "actual_direction": "PENDING",
                    "direction_match": None,
                    "impact_estimation_error_pp": np.nan,
                    "validation_method": "HAC-ITS",
                    "estimated_effect": np.nan,
                    "ci_lower": np.nan,
                    "ci_upper": np.nan,
                    "its_p_value": np.nan,
                    "validation_status": "INSUFFICIENT_DATA",
                    "confidence_score": float(ev.get("confidence_score", 0.5)),
                }
            )
            continue

        res = analyze_historical_event_impact(weekly_demand, occ_dt, window_weeks=6)
        hac_res = run_hac_its(port_weekly, "week_start", "demand", occ_dt, add_seasonality=False)
        if not res.get("sufficient_data"):
            continue

        actual_pct = float(res["pct_deviation"])
        actual_dir = "POSITIVE" if actual_pct > 1.0 else ("NEGATIVE" if actual_pct < -1.0 else "NEUTRAL")
        dir_match = (expected_dir == actual_dir) if expected_dir in {"POSITIVE", "NEGATIVE"} else None
        est_err = abs(actual_pct - pred_pct)

        rows.append(
            {
                **base_meta,
                "status": "COMPLETED",
                "predicted_direction": expected_dir,
                "predicted_impact_pct": pred_pct,
                "actual_deviation_pct": round(actual_pct, 2),
                "actual_direction": actual_dir,
                "direction_match": dir_match,
                "impact_estimation_error_pp": round(est_err, 2),
                "validation_method": "HAC-ITS (Newey-West)",
                "estimated_effect": hac_res.get("estimated_effect"),
                "ci_lower": hac_res.get("ci_lower"),
                "ci_upper": hac_res.get("ci_upper"),
                "its_p_value": hac_res.get("p_value"),
                "validation_status": hac_res.get("validation_status", "NO_DETECTABLE_EFFECT"),
                "confidence_score": float(ev.get("confidence_score", 0.5)),
            }
        )

    reg_df = pd.DataFrame(rows)
    out_path = events_dir / "event_prediction_register.parquet"
    reg_df.to_parquet(out_path, index=False)
    logger.info("Built Event Prediction Register (%d events) at %s", len(reg_df), out_path)
    return reg_df
