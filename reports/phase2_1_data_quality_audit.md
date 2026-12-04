# Phase 2.1 Data Quality & Point-in-Time Audit

## 1. FRED Industrial & Valve PPI Panel (`data/industrial_proxies/fred_industrial_panel.parquet`)
- **Series Audited:** 15 monthly series (`INDPRO`, `IPMAN`, `TCU`, `IPG332S`, `IPG325S`, `NEWORDER`, `PCU332911332911`, `WPU114902`, `TLWSCONS`, `TLPBLCONS`, `TLMFGCONS`, `TLNRESCONS`, `PPIACO`, `DCOILWTICO`, `DCOILBRENTEU`), `2002-01-01` onward, `0` missing values after monthly alignment.
- **Point-in-Time Defect Fixed:**
  1. `DCOILWTICO` and `DCOILBRENTEU` previously included `2026-12-01` (an incomplete 3-day partial month!). Incomplete current-month observations are now excluded.
  2. Added `release_lag_days` (`45` days for monthly Census/Fed/BLS series; `2` days for completed monthly oil averages) and `available_as_of_date` so downstream forecasting features can enforce strict point-in-time availability without look-ahead leakage.

## 2. UN Comtrade HS 8481 (`data/industrial_proxies/comtrade_hs8481_valves.parquet`)
- **Verified:** 24 annual World import (`flowCode='M'`) records (`2018–2023`) for USA (`842`), Germany (`276`), UK (`826`), and Japan (`392`); `0` duplicates, `0` missing years in `2018–2023`.
- **Adequacy Assessment:** 24 annual observations (only 2 pre-2020 years) are **insufficient** for Synthetic Control (`INSUFFICIENT_DATA`) and underpowered for asymptotic cluster-robust DiD (`n_clusters = 4`, `NO_DETECTABLE_EFFECT`).
