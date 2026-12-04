# Phase 2 Management Executive Report — Bray Industrial Valve Demand Intelligence

**Prepared on Branch:** `phase-2/industrial-valve-causal-intelligence`  
**Strict Evidence Separation:** This report explicitly separates (A) peer-reviewed research, (B) public industrial/trade proxy datasets, (C) our statistical estimates, and (D) what requires Bray ERP data.

---

### 1. What external factors have credible research support as potential industrial demand drivers?
Verified peer-reviewed studies support: (i) **Global aggregate demand vs precautionary oil shocks** (Kilian 2009, *AER*, `10.1257/aer.99.3.1053`), (ii) **Public & water infrastructure investment** (Abiad, Furceri & Topalova 2016 / IMF, `10.1016/j.jmacro.2016.07.005`), (iii) **Import tariffs & trade policy** (Amiti, Redding & Weinstein 2019, *JEP*, `10.1257/jep.33.4.187`; Fajgelbaum et al. 2020, *QJE*, `10.1093/qje/qjz036`), (iv) **Upstream supply-chain disruptions** (Carvalho et al. 2021, *QJE*, `10.1093/qje/qjaa044`), and (v) **Policy/macro uncertainty shocks** (Bloom 2009, *Econometrica*, `10.3982/ECTA6248`).

### 2. What are their proposed economic and operational transmission mechanisms?
- **Infrastructure Capex:** Public funding → municipal/EPC tender awards → civil & piping construction → valve packages (6–18 month lag).
- **Industrial & Process Activity:** Capacity utilisation & chemical/manufacturing output → debottlenecking & automation retrofits → actuated/control/isolation valve procurement (1–9 months MRO; 6–18 months capex).
- **Tariffs & Trade Policy:** Tariff announcement → pre-enactment stockpiling (-2 to 0 months) → post-enactment import price pass-through & supplier substitution (0–6 months).
- **Supply-Chain Disruptions:** Foundry/port bottlenecks → multi-tier propagation → shipment delays & backup sourcing.
- **Uncertainty Shocks:** Real-options "wait-and-see" pause on irreversible greenfield FIDs, while MRO replacement remains resilient.

### 3. Which industries and applications may be exposed?
Mapped in our **Industrial Driver Taxonomy** (`A–I`) and **Knowledge Graph** (`kg_relationships.parquet`): Water & Wastewater (Butterfly, Gate, Check), Oil & Gas / Refining (Gate, Ball, Safety, Control), Chemicals & Petrochemicals (Control, Ball, Butterfly, Safety), Power & Clean Hydrogen/CCUS (Control, Safety, Gate), and Discrete/Process Manufacturing (Ball, Butterfly, Control).

### 4. What historical industrial datasets were identified and actually tested?
- **FRED Industrial & Valve PPI Panel** (15 monthly series, `2002-01` to `2026-12`, 4,474 rows): including `PCU332911332911` (Industrial Valve Manufacturing PPI), `WPU114902` (Industrial & Fluid Power Valves PPI), `TLWSCONS` (Water Supply Construction), `TLPBLCONS`, `TLMFGCONS`, `IPG332S` (Fabricated Metal IP), `IPG325S` (Chemicals IP), `NEWORDER`, `INDPRO`, `DCOILWTICO`, `DCOILBRENTEU`.
- **UN Comtrade HS 8481** (24 annual country-year observations, `2018–2023`, USA, Germany, UK, Japan World imports).
- **Oil Shock Decomposition** (`295` monthly observations, `15` large oil-specific residual shocks).

### 5. Which hypotheses were empirically validated using public data?
Across **6 formal pilot tests** with Newey-West HAC, clustered FE, and Benjamini-Hochberg FDR correction:
- **Pilot 2a (`Local Projections h=3m`, Chemicals IP `IPG325S` → Fabricated Metal IP `IPG332S`):** Estimated +0.3968% cumulative response per 1% monthly chemical IP growth (`p = 0.0022`, `FDR p = 0.0044`) → classified as **`ASSOCIATION_ONLY`**.

### 6. Which results support a causal interpretation?
**None** of the public proxy pilot tests achieved `CAUSAL_EVIDENCE_SUPPORTED`. Our framework intentionally refuses to overclaim causality from aggregate macro/price/trade proxies.

### 7. Which findings are only associations?
- Chemicals IP (`IPG325S`) → Fabricated Metal IP (`IPG332S`) at 3-month horizon (`ASSOCIATION_ONLY`).

### 8. Which hypotheses remain untested or inconclusive?
- **Water Construction → Valve PPI (`h=6m`):** `NO_DETECTABLE_EFFECT` (`p = 0.9931`).
- **Oil-specific residual shock → Industrial Valve PPI (`h=6m`):** `NO_DETECTABLE_EFFECT` (`p = 0.1920`, `FDR p = 0.2880`).
- **US HS 8481 Imports Post-2020 DiD:** `NO_DETECTABLE_EFFECT` (`p = 0.2436`); **Synthetic Control:** `INSUFFICIENT_DATA` (only 2 pre-2020 years).
- **HAC-ITS on Water Construction (Nov 2021) & Valve PPI (Jul 2018):** `IDENTIFICATION_FAILED` (pre-period placebo tests failed).

### 9. What cannot be proven without Bray ERP data?
- SKU-level, valve-family-level (`Gate`, `Ball`, `Butterfly`, `Control`, `Safety`, `Check`), customer-industry, and project-level demand elasticities, anticipation/stockpiling behavior, and cancellation vs shipment lags.

### 10. What additional ERP fields would improve identification?
`mro_vs_new_project`, `project_stage`, `valve_application`, `product_material`, `pressure_class`, `product_size`, `sourcing_country`, `actual_shipped_quantity`, `order_creation_date`, and `cancellation_date` (all supported as optional fields in `ERPAdapter`).

### 11. How will the platform use validated intelligence to improve forecasting?
Chronos-2 remains the core zero-shot forecasting engine (62.45% WAPE vs 68.76% Moving Average on benchmark). Causal intelligence supplies **only** point-in-time validated external features and transparent, separated scenario adjustments — never ad-hoc overrides.

### 12. What should be prioritised in the next phase?
1. Ingest historical Bray ERP order/shipment/cancellation exports via `ERPAdapter`.
2. Re-run Pilots 1–3 on real Bray customer-industry × valve-family panels (`MRO` vs `Project` split).
3. Promote relationships that pass parallel-trends, placebo, and out-of-sample checks into Chronos-2 covariate features.
