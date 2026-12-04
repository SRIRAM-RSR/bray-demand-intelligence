# Phase 2 Industrial Dataset Suitability & Proxy Assessment

> **Core Principle:** Public industrial, construction, and HS 8481 trade datasets validate **macro-industrial activity, project spending, and aggregate valve trade**. None of them is a substitute for Bray's internal SKU-level sales/order ERP data. `UCI Online Retail II` is retained strictly as a software-engineering and forecasting benchmark and is **never** used to fabricate industrial valve demand labels.

---

## 1. Assessed & Selected Reproducible Proxy Datasets

| Dataset / Series | Provider | Official Access | License | Coverage & Freq | Granularity | Causal Identification Suitability | Key Limitations |
|---|---|---|---|---|---|---|---|
| **FRED Industrial & Valve PPI Panel** (`INDPRO`, `IPMAN`, `TCU`, `IPG332S`, `IPG325S`, `NEWORDER`, `PCU332911332911`, `WPU114902`, `TLWSCONS`, `TLPBLCONS`, `TLMFGCONS`, `TLNRESCONS`, `PPIACO`, `DCOILWTICO`, `DCOILBRENTEU`) | Federal Reserve Bank of St. Louis (FRED / US Census / BLS / EIA) | Direct CSV (`fredgraph.csv?id=...`), no API key | Public Domain / US Gov | 2002-01 to 2026-12 (Monthly, 298–300 obs/series) | US macro, sector NAICS 332/325/332911, construction spending | **High for macro/sector Local Projections & ITS** | US-centric; PPI measures price pressure rather than physical valve unit volume; construction spending includes civil works |
| **UN Comtrade HS 8481** (*Taps, Cocks, Valves & Similar Appliances*) | United Nations Comtrade | Public Preview REST API (`comtradeapi.un.org/public/v1/preview/C/A/HS`) | UN Open Data | 2018–2023 (Annual) | Country-level aggregate HS 8481 imports (USA, Germany, UK, Japan) | **Moderate for cross-country trade shifts** | Annual frequency limits dynamic lag precision; aggregates all HS 8481 valves (residential + industrial); public preview rate-limited |
| **Oil Market Shock Decomposition** (`oil_market_shocks.parquet`) | Derived from FRED `DCOILWTICO`, `INDPRO`, `PPIACO` | Local reproducible script (`oil_shocks.py`) | Public Domain | 2002–2026 (Monthly, 295 obs) | US/Global macro residual | **Moderate (proxy decomposition)** | Uses US `INDPRO` rather than Kilian (2009) global dry-cargo freight index; not an exact SVAR replication |
| **UCI Online Retail II** | UCI ML Repository | Direct HTTP `.xlsx` | CC BY 4.0 | 2009-12 to 2011-12 (Weekly/Txn) | 5,304 retail SKUs | **Software & Chronos-2 benchmark ONLY** | Non-industrial giftware/wholesale; must never be used to claim industrial valve causality |

---

## 2. Investigated but Not Selected / Restricted Sources
- **Proprietary EPC Project Databases (IHS / Wood Mackenzie / Industrial Info Resources):** Commercial subscription required; not publicly reproducible.
- **Bray International ERP Exports:** Not yet provisioned; adapter contract (`ERPAdapter`) is ready and tested with synthetic schema fixtures.

---

## 3. Proxy-to-Actual Outcome Separation
1. `TLWSCONS` / `TLMFGCONS` measure **construction expenditure** (Stage 5 of demand chain), not valve purchase orders.
2. `IPG332S` / `IPG325S` measure **industry production** (Stage 1), not Bray shipments.
3. `PCU332911332911` measures **US industrial valve manufacturer pricing**, not unit quantities.
4. `HS 8481` measures **aggregate national valve trade value/weight**, not Bray SKU market share or valve family (`Gate`, `Ball`, `Butterfly`, `Control`, `Safety`, `Check`).
