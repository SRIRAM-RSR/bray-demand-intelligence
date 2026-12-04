# Phase 2.1 Oil Shock Methodology Audit

**Audited Module:** `src/event_intelligence/oil_shocks.py`  

## Comparison: Current Implementation vs Kilian (2009)

| Dimension | Kilian (2009, *AER*) | Current `oil_shocks.py` |
|---|---|---|
| **Variables** | Global crude oil production (`% chg`), Global real economic activity (dry-cargo ocean freight index), Real price of oil | US `INDPRO` log-growth, WTI (`DCOILWTICO`) nominal log-return |
| **Model** | 3-variable Structural VAR(24) | Single-equation OLS (`wti_log_ret ~ indpro_growth + lag1 + lag2`) |
| **Identification** | Cholesky recursive ordering (oil supply -> agg demand -> oil-specific demand) | Orthogonal residual relative to US `INDPRO` only |
| **Shock Separation** | Separates Oil Supply vs Global Aggregate Demand vs Oil-Specific Demand | **Does NOT separate** oil supply shocks from oil-specific demand shocks |

## Hardening Applied
- Renamed primary residual column to `single_eq_indpro_oil_residual_proxy` (preserving `oil_specific_residual_shock` alias for compatibility) and added `r_squared` and explicit `methodology_note` stating it is a **simplified single-equation US-INDPRO proxy**, not a Kilian (2009) SVAR replication.
