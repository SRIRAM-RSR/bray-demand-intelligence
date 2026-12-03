"""Forward-Looking Event Scenario Simulation Engine & Event Prediction Register."""

from __future__ import annotations

from datetime import datetime, timezone
import uuid
import pandas as pd


SCENARIO_MULTIPLIERS: dict[str, dict[str, float]] = {
    "Import Tariff Increase": {"Baseline": 0.0, "Moderate": 0.08, "Severe": 0.18},
    "Commodity Price Surge (Steel/Oil)": {"Baseline": 0.0, "Moderate": -0.05, "Severe": -0.14},
    "Infrastructure / Refinery Expansion": {"Baseline": 0.0, "Moderate": 0.10, "Severe": 0.25},
    "Supplier / Port Disruption": {"Baseline": 0.0, "Moderate": -0.12, "Severe": -0.28},
    "Custom Event": {"Baseline": 0.0, "Moderate": 0.05, "Severe": 0.15},
}


def run_event_scenario(
    baseline_forecast_df: pd.DataFrame,
    event_type: str,
    event_title: str,
    severity: str = "Moderate",
    custom_pct_override: float | None = None,
    affected_skus: list[str] | None = None,
    geography: str = "Global",
) -> tuple[pd.DataFrame, dict]:
    """Generate a transparent, separated Scenario-Adjusted Forecast from Chronos-2 baseline."""
    df = baseline_forecast_df.copy()
    if "model_name" in df.columns:
        df = df[df["model_name"] == "Chronos-2"].copy()

    default_pct = SCENARIO_MULTIPLIERS.get(event_type, SCENARIO_MULTIPLIERS["Custom Event"]).get(severity, 0.0)
    adj_pct = (custom_pct_override / 100.0) if custom_pct_override is not None else default_pct

    if affected_skus:
        is_affected = df["sku_id"].isin(affected_skus)
    else:
        is_affected = pd.Series(True, index=df.index)

    df["chronos2_baseline_p50"] = df["forecast_p50"]
    df["event_adjustment_pct"] = 0.0
    df.loc[is_affected, "event_adjustment_pct"] = adj_pct * 100.0

    df["event_adjustment_qty"] = df["chronos2_baseline_p50"] * (df["event_adjustment_pct"] / 100.0)
    df["scenario_adjusted_p50"] = (df["chronos2_baseline_p50"] + df["event_adjustment_qty"]).clip(lower=0.0)

    # Widen uncertainty interval proportional to |adjustment|
    uncertainty_factor = 1.0 + abs(adj_pct) * 0.5
    df["scenario_p10"] = (df["forecast_p10"] * (1.0 + adj_pct) / uncertainty_factor).clip(lower=0.0)
    df["scenario_p90"] = (df["forecast_p90"] * (1.0 + adj_pct) * uncertainty_factor).clip(lower=0.0)

    scenario_meta = {
        "scenario_id": f"SCN-{uuid.uuid4().hex[:8].upper()}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "event_title": event_title,
        "event_type": event_type,
        "severity": severity,
        "geography": geography,
        "applied_adjustment_pct": round(adj_pct * 100.0, 2),
        "affected_skus_count": int(df.loc[is_affected, "sku_id"].nunique()),
        "baseline_total_demand": float(df["chronos2_baseline_p50"].sum()),
        "adjusted_total_demand": float(df["scenario_adjusted_p50"].sum()),
        "net_impact_qty": float(df["event_adjustment_qty"].sum()),
    }
    return df, scenario_meta
