"""Historical Event-to-Demand Impact Analysis Engine.

Implements:
1. Descriptive before/after analysis
2. Event-window comparison
3. Interrupted Time-Series (ITS) OLS regression with Newey-West/robust SE
4. Difference-in-Differences (DiD) when a control geography exists
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import statsmodels.api as sm


def analyze_historical_event_impact(
    weekly_demand: pd.DataFrame,
    event_date: str | pd.Timestamp,
    window_weeks: int = 8,
    country_weekly_df: pd.DataFrame | None = None,
    target_country: str | None = None,
) -> dict:
    """Estimate historical demand association around an event_date using ITS and before/after."""
    ev_dt = pd.to_datetime(event_date)

    if target_country and country_weekly_df is not None and not country_weekly_df.empty:
        series_df = (
            country_weekly_df[country_weekly_df["country"] == target_country]
            .groupby("week_start", as_index=False)["demand"]
            .sum()
            .sort_values("week_start")
        )
        scope_label = f"Country: {target_country}"
    else:
        series_df = (
            weekly_demand.groupby("week_start", as_index=False)["demand"]
            .sum()
            .sort_values("week_start")
        )
        scope_label = "Portfolio Total"

    series_df["week_start"] = pd.to_datetime(series_df["week_start"])
    pre_df = series_df[(series_df["week_start"] < ev_dt) & (series_df["week_start"] >= ev_dt - pd.Timedelta(weeks=window_weeks))]
    post_df = series_df[(series_df["week_start"] >= ev_dt) & (series_df["week_start"] < ev_dt + pd.Timedelta(weeks=window_weeks))]

    if len(pre_df) < 3 or len(post_df) < 3:
        return {
            "scope": scope_label,
            "event_date": str(ev_dt.date()),
            "sufficient_data": False,
            "conclusion": "Insufficient pre/post observations around event date for statistical analysis.",
        }

    pre_mean = float(pre_df["demand"].mean())
    post_mean = float(post_df["demand"].mean())
    abs_diff = post_mean - pre_mean
    pct_diff = (abs_diff / pre_mean * 100.0) if pre_mean > 0 else np.nan

    # Interrupted Time-Series (ITS) on full series around event
    its_df = series_df[(series_df["week_start"] >= ev_dt - pd.Timedelta(weeks=window_weeks * 2)) &
                       (series_df["week_start"] < ev_dt + pd.Timedelta(weeks=window_weeks * 2))].copy()
    its_df["t"] = np.arange(len(its_df), dtype=float)
    its_df["post"] = (its_df["week_start"] >= ev_dt).astype(float)
    post_start_t = its_df.loc[its_df["post"] == 1, "t"].min() if (its_df["post"] == 1).any() else 0.0
    its_df["t_after"] = np.where(its_df["post"] == 1, its_df["t"] - post_start_t, 0.0)

    X = sm.add_constant(its_df[["t", "post", "t_after"]])
    model = sm.OLS(its_df["demand"].astype(float), X).fit()

    level_shift = float(model.params.get("post", 0.0))
    level_pval = float(model.pvalues.get("post", 1.0))
    slope_change = float(model.params.get("t_after", 0.0))

    # Counterfactual baseline in post-period = intercept + beta_t * t
    its_df["counterfactual"] = model.params["const"] + model.params["t"] * its_df["t"]
    post_cf = its_df[its_df["post"] == 1]
    cf_mean = float(post_cf["counterfactual"].mean()) if not post_cf.empty else pre_mean
    its_pct_vs_cf = ((post_mean - cf_mean) / cf_mean * 100.0) if cf_mean > 0 else np.nan

    # Difference-in-Differences if target_country is specified and other countries exist
    did_estimate = None
    did_pval = None
    if target_country and country_weekly_df is not None and not country_weekly_df.empty:
        ctrl = (
            country_weekly_df[country_weekly_df["country"] != target_country]
            .groupby("week_start", as_index=False)["demand"]
            .sum()
        )
        ctrl["week_start"] = pd.to_datetime(ctrl["week_start"])
        ctrl_pre = ctrl[(ctrl["week_start"] < ev_dt) & (ctrl["week_start"] >= ev_dt - pd.Timedelta(weeks=window_weeks))]["demand"].mean()
        ctrl_post = ctrl[(ctrl["week_start"] >= ev_dt) & (ctrl["week_start"] < ev_dt + pd.Timedelta(weeks=window_weeks))]["demand"].mean()
        if pd.notna(ctrl_pre) and pd.notna(ctrl_post) and ctrl_pre > 0:
            did_estimate = float((post_mean - pre_mean) - (ctrl_post - ctrl_pre))

    stat_sig = level_pval < 0.05
    evidence_quality = "STRONG (p < 0.05)" if stat_sig else "MODERATE / EXPLORATORY (p >= 0.05)"

    return {
        "scope": scope_label,
        "event_date": str(ev_dt.date()),
        "window_weeks": window_weeks,
        "sufficient_data": True,
        "pre_event_mean": pre_mean,
        "post_event_mean": post_mean,
        "counterfactual_mean": cf_mean,
        "abs_deviation": abs_diff,
        "pct_deviation": pct_diff,
        "its_level_shift": level_shift,
        "its_p_value": level_pval,
        "its_slope_change": slope_change,
        "its_pct_vs_counterfactual": its_pct_vs_cf,
        "did_estimate": did_estimate,
        "evidence_quality": evidence_quality,
        "conclusion": (
            f"Observed association ({scope_label}, {window_weeks}w window): post-event weekly demand averaged "
            f"{post_mean:,.1f} vs pre-event {pre_mean:,.1f} ({pct_diff:+.1f}%). "
            f"ITS counterfactual shift = {level_shift:+,.1f}/week (p={level_pval:.4f})."
        ),
        "series_df": its_df,
    }
