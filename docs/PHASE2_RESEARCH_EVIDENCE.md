# Phase 2 Research Evidence Registry

> **Strict Provenance Rule:** Every citation below is a verified peer-reviewed or institutional publication with a real DOI. Research findings are strictly separated from empirical estimates produced by this platform.

## HYP-001: Oil market shocks (Supply vs Aggregate Demand vs Precautionary Demand)
- **Citation:** Lutz Kilian (2009). *Not All Oil Price Shocks Are Alike: Disentangling Demand and Supply Shocks in the Crude Oil Market*. American Economic Review (Vol. 99, No. 3, pp. 1053-1069).
- **DOI / URL:** https://doi.org/10.1257/aer.99.3.1053
- **Proposed Mechanism:** Global aggregate demand shocks expand industrial and energy capex, whereas precautionary/supply oil shocks raise input costs without boosting real industrial demand.
- **Target Industry & Application:** Oil & Gas; Petrochemicals; Energy-Intensive Manufacturing | Upstream/midstream flow isolation, refinery process control
- **Potentially Relevant Valve Families:** Gate; Ball; Control; Safety
- **Methodology & Variables:** Structural Vector Autoregression (SVAR) with recursive identification (Global crude oil production, global real economic activity (dry cargo freight index), real oil price)
- **Main Research Finding:** Oil price increases driven by global aggregate demand shocks have positive/transitory effects on real activity, whereas oil-market-specific demand shocks depress real activity and raise prices.
- **Expected Direction & Lag:** MIXED (Depends on shock origin) | 3-18 months
- **Limitations & Conflicting Findings:** Macro SVAR identifies aggregate GDP/CPI responses, not valve-specific capex. Subsequent literature debates exact dry-cargo index detrending (Hamilton 2021).
- **Validation Status:** Independent: `PEER_REVIEWED_ESTABLISHED` | Bray-Specific: `RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED`

## HYP-002: Public infrastructure & water/utility capital expenditure
- **Citation:** Abdul Abiad, Davide Furceri, Petia Topalova (extending IMF 2014 WEO Ch. 3) (2016). *The macroeconomic effects of public investment: Evidence from advanced economies*. Journal of Macroeconomics (Vol. 50, pp. 224-240) / IMF.
- **DOI / URL:** https://doi.org/10.1016/j.jmacro.2016.07.005
- **Proposed Mechanism:** Public infrastructure investment stimulates construction and utility network buildouts, raising equipment and piping procurement over multi-quarter horizons.
- **Target Industry & Application:** Water & Wastewater Utilities; Public Infrastructure; Construction | Water distribution mains, treatment plant isolation and flow control
- **Potentially Relevant Valve Families:** Butterfly; Gate; Check; Control
- **Methodology & Variables:** Local Projections (Jorda 2005) using forecast errors of public investment (Public investment-to-GDP, real GDP, private investment, public debt)
- **Main Research Finding:** An unanticipated 1% of GDP increase in public investment raises output by ~0.4% in the same year and ~1.5% after 4 years, crowding in private investment during slack periods.
- **Expected Direction & Lag:** POSITIVE | 6-18 months
- **Limitations & Conflicting Findings:** Macro public investment includes non-piping civil infrastructure. Multipliers are smaller during high-employment expansions or when financed by distortionary taxes.
- **Validation Status:** Independent: `PEER_REVIEWED_ESTABLISHED` | Bray-Specific: `RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED`

## HYP-003: Import tariffs and trade protectionism
- **Citation:** Mary Amiti, Stephen J. Redding, David E. Weinstein (2019). *The Impact of the 2018 Tariffs on Prices and Welfare*. Journal of Economic Perspectives (Vol. 33, No. 4, pp. 187-210).
- **DOI / URL:** https://doi.org/10.1257/jep.33.4.187
- **Proposed Mechanism:** Tariffs pass through completely to domestic import prices, disrupting intermediate input sourcing, shifting trade toward non-targeted suppliers, and altering order timing.
- **Target Industry & Application:** Industrial Equipment Distributors; Cross-Border Manufacturing | Imported commodity and industrial valves (HS 8481)
- **Potentially Relevant Valve Families:** Gate; Ball; Butterfly; Check
- **Methodology & Variables:** Event-study & Difference-in-Differences across HS-10 product-country import varieties (US Census monthly HS-10 import values, quantities, unit values, tariff schedules)
- **Main Research Finding:** Complete pass-through of 2018 tariffs to US domestic import prices, significant reductions in imported varieties, and supply-chain reorganization.
- **Expected Direction & Lag:** MIXED (Import volume down; domestic/third-country substitution up) | -2 to +6 months
- **Limitations & Conflicting Findings:** Short-run 2018 window; valve-specific domestic substitution requires Bray ERP sourcing data. Long-run domestic substitution elasticity varies by product complexity.
- **Validation Status:** Independent: `PEER_REVIEWED_ESTABLISHED` | Bray-Specific: `RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED`

## HYP-004: Tariff incidence and import variety contraction
- **Citation:** Pablo D. Fajgelbaum, Pinelopi K. Goldberg, Patrick J. Kennedy, Amit K. Khandelwal (2020). *The Return to Protectionism*. The Quarterly Journal of Economics (Vol. 135, No. 1, pp. 1-55).
- **DOI / URL:** https://doi.org/10.1093/qje/qjz036
- **Proposed Mechanism:** Targeted tariff increases reduce targeted import quantities sharply while raising domestic producer input costs in downstream manufacturing.
- **Target Industry & Application:** Manufacturing; Industrial Machinery & Components | Imported valve assemblies, actuators, and castings
- **Potentially Relevant Valve Families:** Gate; Ball; Butterfly; Control
- **Methodology & Variables:** Triple-difference / Event-study across HS-10 products and countries (Monthly US import/export values and quantities at HS-10 level, tariff rates)
- **Main Research Finding:** Targeted import varieties fell ~31.7% on average with near-complete tariff pass-through to duty-inclusive import prices.
- **Expected Direction & Lag:** NEGATIVE (for tariffed imports) | 0-6 months
- **Limitations & Conflicting Findings:** Aggregate trade response does not separate MRO vs project valve orders. Retaliatory tariffs simultaneously hurt export-oriented domestic manufacturers.
- **Validation Status:** Independent: `PEER_REVIEWED_ESTABLISHED` | Bray-Specific: `RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED`

## HYP-005: Natural disasters and upstream supply-chain disruptions
- **Citation:** Vasco M. Carvalho, Makoto Nirei, Yukiko U. Saito, Alireza Tahbaz-Salehi (2021). *Supply Chain Disruptions: Evidence from the Great East Japan Earthquake*. The Quarterly Journal of Economics (Vol. 136, No. 2, pp. 1255-1321).
- **DOI / URL:** https://doi.org/10.1093/qje/qjaa044
- **Proposed Mechanism:** Localized disasters propagate upstream and downstream through input-output linkages, reducing output of affected firms and their direct/indirect customers and suppliers.
- **Target Industry & Application:** Global Manufacturing; Automotive; Industrial Components | Castings, actuators, precision machined valve components
- **Potentially Relevant Valve Families:** All Families (via component bottlenecks)
- **Methodology & Variables:** Difference-in-Differences & Event Study using firm-level supplier-customer network (Firm-level sales, Tokyo Shoko Research supplier-customer links, disaster zone exposure)
- **Main Research Finding:** Disruptions propagated up to 4 degrees of separation in supply networks, reducing annual sales growth of directly and indirectly exposed firms.
- **Expected Direction & Lag:** NEGATIVE (Short-term shipment/supply contraction) | 0-6 months
- **Limitations & Conflicting Findings:** Firm-level Japanese network data is proprietary; public proxies only capture aggregate trade/IP. Firms with diversified multi-sourcing recovered substantially faster.
- **Validation Status:** Independent: `PEER_REVIEWED_ESTABLISHED` | Bray-Specific: `RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED`

## HYP-006: Macroeconomic & policy uncertainty shocks
- **Citation:** Nicholas Bloom (2009). *The Impact of Uncertainty Shocks*. Econometrica (Vol. 77, No. 3, pp. 623-685).
- **DOI / URL:** https://doi.org/10.3982/ECTA6248
- **Proposed Mechanism:** Spikes in economic/policy uncertainty cause firms to pause irreversible capital expenditure and hiring ('wait-and-see' real options effect), followed by a rebound.
- **Target Industry & Application:** Capital Goods; Process Industries; EPC Projects | New-project valve packages (FID-dependent)
- **Potentially Relevant Valve Families:** Control; Safety; Gate; Ball
- **Methodology & Variables:** VAR & Structural Real-Options Simulation (Stock-market volatility (VXO), Industrial Production, employment)
- **Main Research Finding:** Uncertainty shocks generate a rapid drop and rebound in industrial output and investment over a 3-to-12 month horizon.
- **Expected Direction & Lag:** NEGATIVE (Short-term capex pause) | 1-9 months
- **Limitations & Conflicting Findings:** Does not isolate MRO vs greenfield project orders without ERP project flags. MRO replacement demand is far less sensitive to real-options deferral than greenfield capex.
- **Validation Status:** Independent: `PEER_REVIEWED_ESTABLISHED` | Bray-Specific: `RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED`

## HYP-007: Dynamic impulse responses to macro & industrial shocks
- **Citation:** Oscar Jorda (2005). *Estimation and Inference of Impulse Responses by Local Projections*. American Economic Review (Vol. 95, No. 1, pp. 161-182).
- **DOI / URL:** https://doi.org/10.1257/0002828053828518
- **Proposed Mechanism:** Methodological framework for estimating horizon-by-horizon causal impulse responses without imposing restrictive VAR lag-structure assumptions.
- **Target Industry & Application:** Cross-Industry Industrial & Macro Validation | Dynamic lag estimation for industrial production and trade responses
- **Potentially Relevant Valve Families:** N/A (Econometric Method)
- **Methodology & Variables:** Local Projections with Newey-West HAC standard errors (Shock series, lagged controls, horizon-h outcomes)
- **Main Research Finding:** Local projections provide consistent, robust impulse response estimates and HAC confidence bands across horizons h = 0, 1, ..., H.
- **Expected Direction & Lag:** Methodological | 0-24 months
- **Limitations & Conflicting Findings:** Requires exogenous or cleanly identified shock series to claim causality. Small-sample variance can be higher than correctly specified VARs at long horizons.
- **Validation Status:** Independent: `PEER_REVIEWED_ESTABLISHED` | Bray-Specific: `IMPLEMENTED_IN_CAUSAL_FRAMEWORK`
