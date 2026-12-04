"""Execute the Three Pre-Bray Validation Pilots on Genuine Public Industrial & Trade Data.

Pilot 1: Infrastructure Investment & Water-Related Demand (TLWSCONS, TLPBLCONS -> IPG332S, WPU114902)
Pilot 2: Industrial Activity & Process-Industry Investment (IPG325S, IPMAN, TLMFGCONS, Oil Shocks -> IPG332S, PCU332911332911)
Pilot 3: Trade Policy & Supply-Chain Disruption (2018 Tariffs & 2020-21 Disruptions -> HS 8481 & Valve PPI)
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

from src.causal_inference.estimators import (
    benjamini_hochberg_fdr,
    run_hac_its,
    run_local_projections,
    run_panel_did,
    run_synthetic_control,
)
from src.event_intelligence.oil_shocks import build_oil_shock_decomposition
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def run_all_pilots(
    fred_panel_path: Path,
    comtrade_path: Path,
    reports_dir: Path,
    out_dir: Path,
) -> tuple[pd.DataFrame, dict]:
    """Run all 3 pilots, apply BH-FDR correction, and export results + reports."""
    out_dir.mkdir(parents=True, exist_ok=True)
    reports_dir.mkdir(parents=True, exist_ok=True)

    fred = pd.read_parquet(fred_panel_path)
    piv = fred.pivot_table(index="date", columns="series_id", values="value", aggfunc="mean").sort_index().reset_index()

    # Log-transform levels for percentage-interpretable Local Projections
    for col in [c for c in piv.columns if c != "date"]:
        piv[f"log_{col}"] = np.log(piv[col].clip(lower=1e-6)) * 100.0

    results: list[dict] = []

    # ------------------------------------------------------------------
    # PILOT 1: Infrastructure Investment & Water-Related Demand
    # ------------------------------------------------------------------
    # 1a. HAC-ITS on Water Supply Construction (TLWSCONS) around US IIJA enactment (Nov 2021)
    p1_its = run_hac_its(
        piv,
        date_col="date",
        outcome_col="log_TLWSCONS",
        event_date="2021-11-15",
        research_question="Pilot 1a: Did US Water Supply Construction Spending (log TLWSCONS) shift after IIJA (Nov 2021)?",
    )
    p1_its["pilot"] = "Pilot 1: Infrastructure & Water"
    results.append(p1_its)

    # 1b. Local Projections: Water Supply Construction shock -> Industrial & Fluid Power Valves PPI (WPU114902) at h=6m
    piv["d_log_TLWSCONS"] = piv["log_TLWSCONS"].diff()
    lp_p1 = run_local_projections(piv, "date", "log_WPU114902", "d_log_TLWSCONS", max_horizon=12, n_lags=3)
    h6_p1 = lp_p1[lp_p1["horizon"] == 6].iloc[0] if not lp_p1[lp_p1["horizon"] == 6].empty else None
    results.append(
        {
            "pilot": "Pilot 1: Infrastructure & Water",
            "method": "Local Projections (h=6m)",
            "research_question": "Pilot 1b: 6-month response of Valve PPI (log WPU114902) to Water Construction growth",
            "estimand": "6-month cumulative response",
            "treatment_definition": "1% monthly growth in TLWSCONS",
            "control_definition": "Lagged outcome & shock controls",
            "outcome_variable": "log_WPU114902",
            "identification_assumptions": "Conditional exogeneity given 3 lags; no anticipatory omitted shock.",
            "sample_period": f"{piv['date'].min().date()} to {piv['date'].max().date()}",
            "sample_size": int(h6_p1["n_obs"]) if h6_p1 is not None else 0,
            "estimated_effect": round(float(h6_p1["impulse_response"]), 4) if h6_p1 is not None else np.nan,
            "std_error": round(float(h6_p1["std_error"]), 4) if h6_p1 is not None else np.nan,
            "ci_lower": round(float(h6_p1["ci_lower"]), 4) if h6_p1 is not None else np.nan,
            "ci_upper": round(float(h6_p1["ci_upper"]), 4) if h6_p1 is not None else np.nan,
            "p_value": round(float(h6_p1["p_value"]), 4) if h6_p1 is not None else np.nan,
            "pre_trend_p_value": np.nan,
            "placebo_result": "N/A",
            "validation_status": "ASSOCIATION_ONLY" if (h6_p1 is not None and h6_p1["p_value"] < 0.05) else "NO_DETECTABLE_EFFECT",
            "limitations": "Measures valve producer price pressure (PPI), not physical valve unit demand.",
        }
    )

    # ------------------------------------------------------------------
    # PILOT 2: Industrial Activity, Process Industries & Oil Shock Decomposition
    # ------------------------------------------------------------------
    # 2a. Local Projections: Chemical Industry IP (IPG325S) growth -> Fabricated Metal IP (IPG332S, valve parent sector) at h=3m
    piv["d_log_IPG325S"] = piv["log_IPG325S"].diff()
    lp_p2 = run_local_projections(piv, "date", "log_IPG332S", "d_log_IPG325S", max_horizon=12, n_lags=3)
    h3_p2 = lp_p2[lp_p2["horizon"] == 3].iloc[0] if not lp_p2[lp_p2["horizon"] == 3].empty else None
    results.append(
        {
            "pilot": "Pilot 2: Industrial & Process Activity",
            "method": "Local Projections (h=3m)",
            "research_question": "Pilot 2a: 3-month response of Fabricated Metal IP (log IPG332S) to Chemicals IP (IPG325S) growth",
            "estimand": "3-month cumulative response",
            "treatment_definition": "1% monthly growth in Chemicals IP (IPG325S)",
            "control_definition": "Lagged outcome & shock controls",
            "outcome_variable": "log_IPG332S",
            "identification_assumptions": "Recursive ordering / conditional exogeneity given 3 lags.",
            "sample_period": f"{piv['date'].min().date()} to {piv['date'].max().date()}",
            "sample_size": int(h3_p2["n_obs"]) if h3_p2 is not None else 0,
            "estimated_effect": round(float(h3_p2["impulse_response"]), 4) if h3_p2 is not None else np.nan,
            "std_error": round(float(h3_p2["std_error"]), 4) if h3_p2 is not None else np.nan,
            "ci_lower": round(float(h3_p2["ci_lower"]), 4) if h3_p2 is not None else np.nan,
            "ci_upper": round(float(h3_p2["ci_upper"]), 4) if h3_p2 is not None else np.nan,
            "p_value": round(float(h3_p2["p_value"]), 4) if h3_p2 is not None else np.nan,
            "pre_trend_p_value": np.nan,
            "placebo_result": "N/A",
            "validation_status": "ASSOCIATION_ONLY" if (h3_p2 is not None and h3_p2["p_value"] < 0.05) else "NO_DETECTABLE_EFFECT",
            "limitations": "IPG332S is NAICS 332 (Fabricated Metal), broader than NAICS 332911 (Industrial Valves).",
        }
    )

    # 2b. Oil-specific residual shock -> Industrial Valve Manufacturing PPI (PCU332911332911) at h=6m
    shocks_df = build_oil_shock_decomposition(fred)
    merged_shk = piv.merge(shocks_df[["date", "oil_specific_residual_shock"]], on="date", how="inner")
    lp_oil = run_local_projections(merged_shk, "date", "log_PCU332911332911", "oil_specific_residual_shock", max_horizon=12, n_lags=3)
    h6_oil = lp_oil[lp_oil["horizon"] == 6].iloc[0] if not lp_oil[lp_oil["horizon"] == 6].empty else None
    results.append(
        {
            "pilot": "Pilot 2: Industrial & Process Activity",
            "method": "Local Projections (h=6m)",
            "research_question": "Pilot 2b: 6-month response of Industrial Valve PPI (log PCU332911332911) to oil-specific residual shock",
            "estimand": "6-month cumulative response",
            "treatment_definition": "1% residual WTI shock orthogonal to US INDPRO",
            "control_definition": "Lagged outcome & shock controls",
            "outcome_variable": "log_PCU332911332911",
            "identification_assumptions": "Proxy decomposition using US INDPRO rather than global dry-cargo index.",
            "sample_period": f"{merged_shk['date'].min().date()} to {merged_shk['date'].max().date()}",
            "sample_size": int(h6_oil["n_obs"]) if h6_oil is not None else 0,
            "estimated_effect": round(float(h6_oil["impulse_response"]), 4) if h6_oil is not None else np.nan,
            "std_error": round(float(h6_oil["std_error"]), 4) if h6_oil is not None else np.nan,
            "ci_lower": round(float(h6_oil["ci_lower"]), 4) if h6_oil is not None else np.nan,
            "ci_upper": round(float(h6_oil["ci_upper"]), 4) if h6_oil is not None else np.nan,
            "p_value": round(float(h6_oil["p_value"]), 4) if h6_oil is not None else np.nan,
            "pre_trend_p_value": np.nan,
            "placebo_result": "N/A",
            "validation_status": "ASSOCIATION_ONLY" if (h6_oil is not None and h6_oil["p_value"] < 0.05) else "NO_DETECTABLE_EFFECT",
            "limitations": "Measures valve price response, not Bray physical order volume.",
        }
    )

    # ------------------------------------------------------------------
    # PILOT 3: Trade Policy & Supply-Chain Disruption (HS 8481 & Valve PPI)
    # ------------------------------------------------------------------
    p3_its = run_hac_its(
        piv,
        date_col="date",
        outcome_col="log_PCU332911332911",
        event_date="2018-07-01",
        research_question="Pilot 3a: Did US Industrial Valve PPI (log PCU332911332911) shift after July 2018 Section 301 tariffs?",
    )
    p3_its["pilot"] = "Pilot 3: Trade Policy & Supply Chain"
    results.append(p3_its)

    if comtrade_path.exists():
        comtrade = pd.read_parquet(comtrade_path)
        if not comtrade.empty and comtrade["reporter_name"].nunique() >= 2:
            comtrade["log_import_val"] = np.log(comtrade["primaryValue"].clip(lower=1.0))
            p3_did = run_panel_did(
                comtrade,
                unit_col="reporter_name",
                time_col="refYear",
                outcome_col="log_import_val",
                treated_units=["United States"],
                event_time=2020,
                research_question="Pilot 3b: Did US HS 8481 valve imports diverge from DE/UK/JP post-2020 supply-chain disruption?",
            )
            p3_did["pilot"] = "Pilot 3: Trade Policy & Supply Chain"
            results.append(p3_did)

            p3_scm = run_synthetic_control(
                comtrade,
                unit_col="reporter_name",
                time_col="refYear",
                outcome_col="log_import_val",
                treated_unit="United States",
                event_time=2020,
            )
        else:
            p3_scm = {"validation_status": "INSUFFICIENT_DATA"}
    else:
        p3_scm = {"validation_status": "INSUFFICIENT_DATA"}

    # Benjamini-Hochberg FDR correction across all pilot p-values
    res_df = pd.DataFrame(results)
    p_list = res_df["p_value"].tolist()
    rej, adj_p = benjamini_hochberg_fdr(p_list, alpha=0.05)
    res_df["fdr_adjusted_p_value"] = [round(p, 4) for p in adj_p]
    res_df["fdr_significant_05"] = rej

    res_df.to_parquet(out_dir / "pilot_causal_results.parquet", index=False)
    lp_p1.to_parquet(out_dir / "lp_pilot1_water_to_valve_ppi.parquet", index=False)
    lp_p2.to_parquet(out_dir / "lp_pilot2_chem_to_fabmetal.parquet", index=False)
    lp_oil.to_parquet(out_dir / "lp_pilot2_oilshock_to_valve_ppi.parquet", index=False)

    # Export markdown reports
    _write_pilot_reports(res_df, p3_scm, reports_dir)
    logger.info("Executed all 3 Pre-Bray Validation Pilots (%d hypothesis tests)", len(res_df))
    return res_df, p3_scm


def _write_pilot_reports(res_df: pd.DataFrame, p3_scm: dict, reports_dir: Path) -> None:
    cols = [
        "pilot",
        "method",
        "outcome_variable",
        "estimated_effect",
        "std_error",
        "p_value",
        "fdr_adjusted_p_value",
        "fdr_significant_05",
        "validation_status",
    ]
    disp = res_df[[c for c in cols if c in res_df.columns]]
    lines = [
        "# Phase 2 Causal Inference Results & Pre-Bray Validation",
        "",
        "## Summary Table (with Benjamini-Hochberg FDR Correction)",
        "",
        disp.to_markdown(index=False),
        "",
        "## Synthetic Control Check (Pilot 3 — UN Comtrade HS 8481 Imports)",
        f"- Result: `{p3_scm}`",
        "",
        "## Detailed Limitations & Identification Notes",
    ]
    for _, r in res_df.iterrows():
        lines.append(f"- **{r.get('research_question')}** (`{r.get('validation_status')}`): {r.get('limitations')}")

    (reports_dir / "phase2_causal_inference_results.md").write_text("\n".join(lines), encoding="utf-8")
    (reports_dir / "phase2_pre_bray_validation.md").write_text("\n".join(lines), encoding="utf-8")
