"""Forecast evaluation metrics (WAPE, MAE, RMSE, MASE, Bias, sMAPE) & model comparisons."""

from __future__ import annotations

import numpy as np
import pandas as pd


def compute_portfolio_metrics(eval_df: pd.DataFrame) -> dict[str, float]:
    """Compute portfolio-level metrics from a DataFrame containing `actual` and `forecast_p50`."""
    if eval_df.empty:
        return {"wape": np.nan, "mae": np.nan, "rmse": np.nan, "bias": np.nan, "smape": np.nan, "mase": np.nan}

    y = eval_df["actual"].to_numpy(dtype=float)
    yhat = eval_df["forecast_p50"].to_numpy(dtype=float)
    err = yhat - y
    abs_err = np.abs(err)

    sum_y = float(np.sum(np.abs(y)))
    wape = float(np.sum(abs_err) / sum_y) if sum_y > 0 else np.nan
    mae = float(np.mean(abs_err))
    rmse = float(np.sqrt(np.mean(err ** 2)))
    bias = float(np.sum(err) / sum_y) if sum_y > 0 else np.nan

    denom = np.abs(y) + np.abs(yhat)
    valid_smape = denom > 0
    smape = float(np.mean(2.0 * abs_err[valid_smape] / denom[valid_smape])) if valid_smape.any() else 0.0

    mase = np.nan
    if "naive_mae" in eval_df.columns:
        valid_mase = eval_df["naive_mae"] > 0
        if valid_mase.any():
            mase = float(np.mean(abs_err[valid_mase] / eval_df.loc[valid_mase, "naive_mae"].to_numpy(dtype=float)))

    return {
        "wape": wape,
        "mae": mae,
        "rmse": rmse,
        "bias": bias,
        "smape": smape,
        "mase": mase,
    }


def build_model_leaderboard(eval_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate evaluation metrics by model_name."""
    rows: list[dict] = []
    for model_name, grp in eval_df.groupby("model_name"):
        m = compute_portfolio_metrics(grp)
        m["model_name"] = model_name
        m["n_observations"] = len(grp)
        m["n_skus"] = int(grp["sku_id"].nunique())
        rows.append(m)
    lb = pd.DataFrame(rows).sort_values("wape", ascending=True).reset_index(drop=True)
    return lb


def compare_models_sku_level(
    eval_df: pd.DataFrame,
    primary_model: str = "Chronos-2",
    baseline_model: str = "MovingAverage",
) -> tuple[pd.DataFrame, dict]:
    """Compare primary_model vs baseline_model at SKU level (win rate, improved/deteriorated)."""
    sku_metrics = (
        eval_df[eval_df["model_name"].isin([primary_model, baseline_model])]
        .assign(abs_err=lambda d: (d["forecast_p50"] - d["actual"]).abs())
        .groupby(["sku_id", "model_name"], as_index=False)
        .agg(mae=("abs_err", "mean"), total_actual=("actual", "sum"))
    )

    piv = sku_metrics.pivot(index="sku_id", columns="model_name", values="mae").dropna()
    if piv.empty or primary_model not in piv.columns or baseline_model not in piv.columns:
        return pd.DataFrame(), {}

    piv["mae_diff"] = piv[baseline_model] - piv[primary_model]  # positive => primary is better
    piv["improved"] = piv["mae_diff"] > 1e-9
    piv["deteriorated"] = piv["mae_diff"] < -1e-9
    piv["tied"] = ~(piv["improved"] | piv["deteriorated"])

    n_total = len(piv)
    n_improved = int(piv["improved"].sum())
    n_deteriorated = int(piv["deteriorated"].sum())
    n_tied = int(piv["tied"].sum())

    p_port = compute_portfolio_metrics(eval_df[eval_df["model_name"] == primary_model])
    b_port = compute_portfolio_metrics(eval_df[eval_df["model_name"] == baseline_model])

    wape_abs_imp = (b_port["wape"] - p_port["wape"]) if (b_port["wape"] and p_port["wape"]) else np.nan
    wape_pct_imp = (wape_abs_imp / b_port["wape"] * 100.0) if (b_port["wape"] and b_port["wape"] > 0) else np.nan

    summary = {
        "primary_model": primary_model,
        "baseline_model": baseline_model,
        "primary_wape": p_port["wape"],
        "baseline_wape": b_port["wape"],
        "wape_abs_improvement": wape_abs_imp,
        "wape_pct_improvement": wape_pct_imp,
        "skus_evaluated": n_total,
        "skus_improved": n_improved,
        "skus_deteriorated": n_deteriorated,
        "skus_tied": n_tied,
        "sku_win_rate_pct": (n_improved / n_total * 100.0) if n_total > 0 else 0.0,
    }
    return piv.reset_index(), summary
