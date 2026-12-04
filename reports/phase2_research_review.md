# Phase 2 Research Review — Industrial Valve Demand Drivers

## 1. Objective
Establish an evidence-first foundation for understanding how external macroeconomic, energy, infrastructure, regulatory, and supply-chain factors transmit into industrial valve demand — without relying on unverified news narratives or raw oil-price correlations.

## 2. Core Research Findings (Verified Peer-Reviewed & Institutional Sources)
1. **Oil Market Shock Decomposition (Kilian 2009, *AER*, DOI: `10.1257/aer.99.3.1053`):**
   - Raw crude oil price movements conflate three distinct structural shocks: crude oil supply shocks, global aggregate demand shocks, and oil-market-specific (precautionary) demand shocks.
   - Global aggregate demand expansions drive positive industrial and energy capex, whereas precautionary oil-price spikes depress real industrial activity.
2. **Public & Water Infrastructure Investment (Abiad, Furceri & Topalova 2016 / IMF 2014 WEO, DOI: `10.1016/j.jmacro.2016.07.005`):**
   - Unanticipated public investment shocks raise output (~0.4% year 0, ~1.5% year 4) and crowd in private investment, transmitting into water/wastewater and utility piping procurement over 6–18 month lags.
3. **Import Tariffs & Trade Policy (Amiti, Redding & Weinstein 2019, *JEP*, DOI: `10.1257/jep.33.4.187`; Fajgelbaum et al. 2020, *QJE*, DOI: `10.1093/qje/qjz036`):**
   - Complete tariff pass-through to domestic import prices causes sharp contraction in targeted import varieties (~31.7% in 2018), pre-enactment stockpiling, and supplier substitution.
4. **Supply-Chain Network Disruptions (Carvalho et al. 2021, *QJE*, DOI: `10.1093/qje/qjaa044`):**
   - Localized disruptions (e.g., 2011 Tohoku earthquake) propagate up to 4 degrees of separation across supplier-customer networks, affecting firms that are neither directly located in the disaster zone nor direct customers of affected plants.
5. **Policy & Macroeconomic Uncertainty (Bloom 2009, *Econometrica*, DOI: `10.3982/ECTA6248`):**
   - Uncertainty spikes induce a "wait-and-see" pause on irreversible capital expenditure (3–9 months), disproportionately affecting greenfield project valve packages relative to recurring MRO demand.
6. **Dynamic Impulse Response Estimation (Jordà 2005, *AER*, DOI: `10.1257/0002828053828518`):**
   - Local Projections provide horizon-by-horizon impulse responses with Newey-West HAC standard errors without imposing restrictive VAR lag assumptions.

## 3. Separation of Research vs Empirical Estimates
- All 7 verified records are stored in `data/research/evidence_registry.parquet` and documented in [PHASE2_RESEARCH_EVIDENCE.md](../docs/PHASE2_RESEARCH_EVIDENCE.md).
- Research findings establish **plausible mechanisms and priors**; they are **not** Bray-specific causal proof until validated against Bray ERP data or clearly labelled public industrial proxies.
