# Phase 2 Baseline Audit Report

**Repository:** `https://github.com/Sriram-Rajasekaran/retail-demand-forecast` (local workspace: `D:\Bray`)  
**Branch:** `phase-2/industrial-valve-causal-intelligence` (branched from `main`, preserving `main`)  
**Audit Date:** 2026-12-03  

---

## 1. Existing Working Functionality (Verified)
1. **Lakehouse & Data Engineering (`src/ingestion/`, `src/validation/`, `src/storage/`):**
   - Reproducible ingestion of **UCI Online Retail II** (`1,067,371` raw rows → `1,032,767` clean Silver rows across `5,304` SKUs; `22,383` cancelled/negative rows audited; `34,604` duplicates dropped).
   - DuckDB + Parquet layered architecture (`raw`, `bronze`, `silver`, `gold`, `forecasts`, `events`) with SHA-256 versioning and `pipeline_runs` audit table.
2. **Demand Analysis & Feature Store (`src/demand_analysis/`, `src/features/`):**
   - Syntetos-Boylan-Croston (SBC) classification (`Lumpy: 2,687`, `Erratic: 1,310`, `Intermittent: 1,061`, `Smooth: 246`), `4,510` forecast-eligible SKUs.
   - Leakage-free causal lag and shifted rolling features (`build_leakage_free_features`).
   - Rolling Z-score anomaly detection (`23,106` SKU-week anomalies).
3. **Forecasting & Rolling-Origin Backtesting (`src/forecasting/`, `src/backtesting/`, `src/evaluation/`):**
   - Official `amazon/chronos-2` (`Chronos2Pipeline`) chunked batch inference (`4,510` SKUs, `52.17s` on CPU, `0` failures).
   - 3-fold chronological rolling-origin backtest (`4,229` SKUs, `49,908` observations/model): **Chronos-2 WAPE = 62.45%** vs **Moving Average WAPE = 68.76%** (+9.18% relative improvement), alongside LightGBM (71.35%), Croston-SBA (98.59%), and Seasonal Naive (116.23%).
   - MLflow experiment tracking (`sqlite:///mlflow.db`).
4. **Enterprise Dashboard & Tests (`app/`, `tests/`):**
   - 10-page Streamlit application with enterprise dark theme (`.streamlit/config.toml`, `app/styles/theme.py`).
   - **10/10 automated tests passing** (`python -m pytest -v`).

---

## 2. Existing but Incomplete Functionality
1. **Event Schema & Lifecycle (`src/models/canonical.py`):** Only tracks `publication_date`, `occurrence_date`, and `effective_date`; lacks `discovery_date`, `announcement_date`, `enactment_date`, `expected_implementation_date`, `actual_implementation_date`, `resolution_date`, anticipation classification, and event status lifecycle.
2. **Event Intelligence (`src/event_intelligence/event_pipeline.py`):** Only ingests 4 FRED series (`DCOILWTICO`, `DCOILBRENTEU`, `PPIACO`, `INDPRO`) and 4 hardcoded 2010–2011 events; treats >6% monthly oil-price changes as events without structural shock decomposition.
3. **Event Validation (`src/monitoring/event_validation.py`):** Uses a fixed `±5.0%` prior without hypothesis IDs, research citations, expected lag windows, confidence intervals, or point-in-time information snapshots.
4. **Scenario Engine (`src/scenario_engine/simulator.py`):** Uses static multiplier table (`SCENARIO_MULTIPLIERS`) unconnected to research evidence, industry exposure, or empirical lag estimates.
5. **ERP Adapter (`src/ingestion/erp_adapter.py`):** Covers core canonical fields but omits optional Bray industrial valve fields (`product_material`, `pressure_class`, `product_size`, `valve_application`, `mro_vs_project`, `project_stage`, `sourcing_country`, `actual_shipped_quantity`).

---

## 3. Defects & Limitations Identified
1. **Unadjusted ITS Standard Errors (`src/event_impact/impact_analyzer.py`):** Current OLS ITS (`y ~ t + post + t_after`) uses homoscedastic standard errors without Newey-West (HAC) autocorrelation adjustment, seasonal controls, or placebo-date diagnostics.
2. **Incomplete DiD Implementation (`src/event_impact/impact_analyzer.py`):** Computes a simple difference of means without group/time fixed effects, clustered standard errors, parallel-trend tests, or p-values.
3. **No Multiple-Testing Correction:** Hypothesis/segment evaluations do not adjust p-values (e.g., Benjamini-Hochberg FDR).
4. **No Causal Evidence Taxonomy:** Outputs do not distinguish `CAUSAL_EVIDENCE_SUPPORTED`, `ASSOCIATION_ONLY`, `RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED`, `EMPIRICALLY_INCONCLUSIVE`, `NO_DETECTABLE_EFFECT`, `INSUFFICIENT_DATA`, and `IDENTIFICATION_FAILED`.
5. **Domain Gap:** No Industrial Valve Demand Driver Taxonomy, Research Evidence Registry, Knowledge Graph, Engine B (Demand-to-Event Discovery), or Pre-Bray Industrial Proxy Datasets.

---

## 4. New Capabilities Required for Phase 2
1. **Industrial Valve Demand Driver Taxonomy** (Categories A–I: Manufacturing, Energy, Water/Environmental, Process Industries, Construction/Infrastructure, Policy/Regulation, Global Trade/Supply Chains, Installed-Base/MRO, Extensible).
2. **Industrial Valve Demand Knowledge Graph** (DuckDB/Parquet many-to-many relational model: Event → Mechanism → Industry → Project → Procurement → Application → Valve Family → Type → SKU).
3. **Research-First Evidence Registry** (`data/research/evidence_registry.parquet`, `docs/PHASE2_RESEARCH_EVIDENCE.md`) with verified academic/institutional citations.
4. **Complementary Intelligence Engines:** Engine A (Event-to-Demand Intelligence) and Engine B (Demand-to-Event Discovery).
5. **Pre-Bray Industrial Proxy Ingestion & 3 Pilots** (FRED Industrial Production, Process Industries, Water/Infrastructure Construction, US/World Bank Macro, UN Comtrade HS 8481 valve trade where accessible).
6. **Rigorous Causal Inference Framework** (HAC-ITS, Panel DiD with parallel-trend & clustered SEs, Dynamic Event Study, Synthetic Control with donor placebo tests, Local Projections, BH-FDR correction).
7. **Extended Dashboard, ERP Readiness & Comprehensive Tests.**

---

## 5. Capabilities Requiring Future Bray ERP Data
- Direct SKU-level, valve-family-level (`Gate`, `Ball`, `Butterfly`, `Control`, `Safety`, `Check`), customer-industry, and project-level causal validation of Bray sales/orders/shipments cannot be proven using public macro or aggregate HS 8481 trade proxies and must be explicitly marked as requiring Bray ERP data.
