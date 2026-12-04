# Phase 2.1 Knowledge Graph & Research Provenance Audit

## Audit Scope
Inspected all 8 relationships (`KG-001`–`KG-008`) in `src/knowledge_graph/valve_kg.py` and all 7 citations (`HYP-001`–`HYP-007`) in `src/research/evidence_registry.py`.

## Findings
1. **Research Provenance:** Every `HYP-*` record cites a verified peer-reviewed publication with an authentic DOI (`10.1257/aer.99.3.1053`, `10.1016/j.jmacro.2016.07.005`, `10.1257/jep.33.4.187`, `10.1093/qje/qjz036`, `10.1093/qje/qjaa044`, `10.3982/ECTA6248`, `10.1257/0002828053828518`).
2. **Unsupported SKU Mapping Check:** Confirmed **zero** direct Event-to-SKU edges exist in `kg_relationships.parquet`; all edges terminate at `Valve Family` / `Valve Type` hypotheses until Bray ERP metadata arrives.
3. **Empirical Status Correction:**
   - `KG-001` (Public Water Spending → Butterfly Valves) was corrected from `ASSOCIATION_ONLY` to `NO_DETECTABLE_EFFECT` to match Pilot 1a (`IDENTIFICATION_FAILED`) and Pilot 1b (`p=0.9931`).
   - `KG-005` (`ASSOCIATION_ONLY`) reflects Pilot 2a (`IPG325S -> IPG332S`, `p=0.0022`, `FDR p=0.0044`) at the parent-sector level, not Bray control valve sales.
   - `KG-002`, `KG-003`, `KG-004`, `KG-007`, `KG-008` remain `RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED`; `KG-006` remains `EMPIRICALLY_INCONCLUSIVE`.
