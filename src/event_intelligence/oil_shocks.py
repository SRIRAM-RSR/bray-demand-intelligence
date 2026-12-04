"""Oil & Commodity Shock Decomposition Submodule.

Distinguishes raw oil price movements from structural demand vs supply/precautionary
residuals inspired by Kilian (2009), while explicitly documenting that US INDPRO
is used as a proxy rather than Kilian's global dry-cargo ocean freight index.
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm


def build_oil_shock_decomposition(
    fred_panel: pd.DataFrame,
    out_path: Path | None = None,
) -> pd.DataFrame:
    """Decompose monthly WTI log-returns into Industrial-Activity-Linked vs Residual Oil Shocks."""
    if fred_panel.empty:
        return pd.DataFrame()

    piv = fred_panel.pivot_table(index="date", columns="series_id", values="value", aggfunc="mean").sort_index()
    required = [c for c in ["DCOILWTICO", "INDPRO", "PPIACO"] if c in piv.columns]
    if len(required) < 3:
        return pd.DataFrame()

    df = piv[required].dropna().copy()
    df["wti_log_ret"] = np.log(df["DCOILWTICO"]).diff() * 100.0
    df["indpro_growth"] = np.log(df["INDPRO"]).diff() * 100.0
    df["ppi_inflation"] = np.log(df["PPIACO"]).diff() * 100.0
    df = df.dropna().copy()

    # Regress oil log-return on contemporaneous & lagged industrial production growth
    df["indpro_lag1"] = df["indpro_growth"].shift(1)
    df["indpro_lag2"] = df["indpro_growth"].shift(2)
    reg_df = df.dropna().copy()

    X = sm.add_constant(reg_df[["indpro_growth", "indpro_lag1", "indpro_lag2"]])
    model = sm.OLS(reg_df["wti_log_ret"], X).fit()

    reg_df["agg_demand_linked_oil_component"] = model.fittedvalues
    reg_df["single_eq_indpro_oil_residual_proxy"] = model.resid
    reg_df["oil_specific_residual_shock"] = model.resid  # backward-compatible alias
    reg_df["is_large_oil_specific_shock"] = reg_df["single_eq_indpro_oil_residual_proxy"].abs() >= (
        2.0 * reg_df["single_eq_indpro_oil_residual_proxy"].std()
    )
    reg_df["r_squared"] = round(float(model.rsquared), 4)
    reg_df["methodology_note"] = (
        "Single-equation OLS proxy (WTI log-return regressed on US INDPRO growth & 2 lags); "
        "NOT a Kilian (2009) 3-variable global SVAR replication (omits global crude oil production & dry-cargo freight index)."
    )
    out = reg_df.reset_index()

    if out_path is not None:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out.to_parquet(out_path, index=False)
    return out
