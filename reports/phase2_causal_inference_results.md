# Phase 2 Causal Inference Results & Pre-Bray Validation

## Summary Table (with Benjamini-Hochberg FDR Correction)

| pilot                                  | method                   | outcome_variable    |   estimated_effect |   std_error |   p_value |   fdr_adjusted_p_value | fdr_significant_05   | validation_status     |
|:---------------------------------------|:-------------------------|:--------------------|-------------------:|------------:|----------:|-----------------------:|:---------------------|:----------------------|
| Pilot 1: Infrastructure & Water        | HAC-ITS (Newey-West)     | log_TLWSCONS        |            33.2884 |      4.6451 |    0      |                 0      | True                 | IDENTIFICATION_FAILED |
| Pilot 1: Infrastructure & Water        | Local Projections (h=6m) | log_WPU114902       |            -0.0002 |      0.0199 |    0.9931 |                 0.9931 | False                | NO_DETECTABLE_EFFECT  |
| Pilot 2: Industrial & Process Activity | Local Projections (h=3m) | log_IPG332S         |             0.3968 |      0.1295 |    0.0022 |                 0.0044 | True                 | ASSOCIATION_ONLY      |
| Pilot 2: Industrial & Process Activity | Local Projections (h=6m) | log_PCU332911332911 |             0.0129 |      0.0099 |    0.192  |                 0.288  | False                | NO_DETECTABLE_EFFECT  |
| Pilot 3: Trade Policy & Supply Chain   | HAC-ITS (Newey-West)     | log_PCU332911332911 |            -9.7926 |      1.8619 |    0      |                 0      | True                 | IDENTIFICATION_FAILED |
| Pilot 3: Trade Policy & Supply Chain   | Panel DiD (Two-Way FE)   | log_import_val      |            -0.0335 |      0.0287 |    0.2436 |                 0.2923 | False                | NO_DETECTABLE_EFFECT  |

## Synthetic Control Check (Pilot 3 — UN Comtrade HS 8481 Imports)
- Result: `{'method': 'Synthetic Control', 'validation_status': 'INSUFFICIENT_DATA'}`

## Detailed Limitations & Identification Notes
- **Pilot 1a: Did US Water Supply Construction Spending (log TLWSCONS) shift after IIJA (Nov 2021)?** (`IDENTIFICATION_FAILED`): Single-series ITS remains vulnerable to concurrent macro shocks; cannot isolate causality without valid control.
- **Pilot 1b: 6-month response of Valve PPI (log WPU114902) to Water Construction growth** (`NO_DETECTABLE_EFFECT`): Measures valve producer price pressure (PPI), not physical valve unit demand.
- **Pilot 2a: 3-month response of Fabricated Metal IP (log IPG332S) to Chemicals IP (IPG325S) growth** (`ASSOCIATION_ONLY`): IPG332S is NAICS 332 (Fabricated Metal), broader than NAICS 332911 (Industrial Valves).
- **Pilot 2b: 6-month response of Industrial Valve PPI (log PCU332911332911) to oil-specific residual shock** (`NO_DETECTABLE_EFFECT`): Measures valve price response, not Bray physical order volume.
- **Pilot 3a: Did US Industrial Valve PPI (log PCU332911332911) shift after July 2018 Section 301 tariffs?** (`IDENTIFICATION_FAILED`): Single-series ITS remains vulnerable to concurrent macro shocks; cannot isolate causality without valid control.
- **Pilot 3b: Did US HS 8481 valve imports diverge from DE/UK/JP post-2020 supply-chain disruption?** (`NO_DETECTABLE_EFFECT`): Small number of clusters (<10) limits asymptotic cluster-robust inference.