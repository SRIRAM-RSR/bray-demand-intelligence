# Phase 2 Limitations and Data Gaps

## 1. Proxy vs Actual Valve Demand Gaps
- **No Bray Internal ERP Data:** Public datasets cannot measure Bray's SKU-level purchase orders, confirmed quantities, shipments, cancellations, or customer-specific project cycles.
- **Price vs Physical Volume:** FRED `PCU332911332911` and `WPU114902` measure industrial valve *producer prices*, not unit demand.
- **Aggregate Trade Granularity:** UN Comtrade `HS 8481` aggregates all taps, cocks, and valves annually without distinguishing Bray's valve families (`Gate`, `Ball`, `Butterfly`, `Control`, `Safety`, `Check`), pressure classes, or materials.
- **Sector Aggregation:** `IPG332S` covers all Fabricated Metal Products (NAICS 332), not exclusively industrial valves.

## 2. Econometric & Identification Limitations
- **HAC-ITS Placebo Failures:** In Pilot 1a (`log_TLWSCONS` post-Nov 2021) and Pilot 3a (`log_PCU332911332911` post-Jul 2018), pre-period midpoint placebo tests were significant (`p < 0.05`), so the framework flagged both as `IDENTIFICATION_FAILED` rather than claiming causal shifts.
- **Short Pre-Period in Comtrade Public Preview:** Only 2 pre-2020 annual periods (2018–2019) were ingested in the public preview window, yielding `INSUFFICIENT_DATA` for Synthetic Control.
- **Oil Shock Proxy:** `oil_market_shocks.parquet` uses US `INDPRO` growth rather than Kilian (2009)'s global dry-cargo ocean freight index, so it is a proxy decomposition rather than an exact SVAR replication.

## 3. Non-Valve Benchmark Retention
- `UCI Online Retail II` remains strictly a software-engineering and Chronos-2 forecasting benchmark (4,510 SKUs, WAPE 62.45% vs Moving Average 68.76%) and is never used to claim industrial valve causality.
