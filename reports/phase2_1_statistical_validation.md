# Phase 2.1 Statistical Validation Report

## Independent Estimator Audit & Hardening (`src/causal_inference/estimators.py`)
1. **HAC-ITS (`run_hac_its`):**
   - **Defect Fixed:** Replaced row-index `t = np.arange(len(data))` with calendar-elapsed months (`(date - min_date).days / 30.4375`) so missing observations do not compress the time axis; raised seasonality threshold to `len >= 36`.
   - **Verified:** Recovers known positive (+25) and negative (-20) shifts with Newey-West HAC SEs, handles AR(1) serial correlation, flags `INSUFFICIENT_DATA` on small samples, and runs midpoint placebo checks.
2. **Panel DiD (`run_panel_did`):**
   - **Defect Fixed:** Raised cluster threshold for `CAUSAL_EVIDENCE_SUPPORTED` from `n_clusters >= 4` to `n_clusters >= 10` (below 10 clusters, asymptotic CR1 SEs are downward-biased and outcomes are capped at `ASSOCIATION_ONLY`).
   - **Verified:** Accurately flags `IDENTIFICATION_FAILED` when pre-treatment parallel trends fail (`pre_trend_p_value < 0.05`).
   - **Limitation Documented:** Two-way FE assumes a common treatment time; staggered adoption requires Callaway & Sant'Anna (2021) or Sun & Abraham (2021).
3. **Dynamic Event Study (`run_dynamic_event_study`):**
   - **Defect Fixed:** Added endpoint binning (`clip(lower=min_rel, upper=max_rel)`) so out-of-window treated periods do not contaminate unit fixed effects.
   - **Verified:** Detects anticipation effects at `k < -1` and recovers dynamic post-treatment coefficients.
4. **Synthetic Control (`run_synthetic_control`) & Local Projections (`run_local_projections`):**
   - **Verified:** Simplex donor weights (`w >= 0, sum(w)=1`), pre-RMSPE, in-space placebo p-values, and Jordà (2005) HAC impulse responses verified on simulated data.
5. **Multiple-Testing Correction (`benjamini_hochberg_fdr`):** Verified monotonic BH-FDR adjusted p-values across pilot tests.
