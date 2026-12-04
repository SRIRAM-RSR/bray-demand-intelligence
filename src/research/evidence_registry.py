"""Research-First Evidence Registry with verified peer-reviewed & institutional citations."""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import pandas as pd


@dataclass(frozen=True)
class ResearchEvidenceRecord:
    hypothesis_id: str
    external_factor: str
    proposed_mechanism: str
    target_industry: str
    target_application: str
    potential_valve_family: str
    research_title: str
    authors: str
    publication_year: int
    journal_or_institution: str
    doi_or_url: str
    source_type: str
    study_period: str
    geographic_scope: str
    methodology: str
    variables_used: str
    main_finding: str
    evidence_strength: str
    conflicting_findings: str
    limitations: str
    replication_requirements: str
    expected_direction: str
    expected_lag: str
    independent_validation_status: str
    bray_validation_status: str


VERIFIED_EVIDENCE_RECORDS: list[ResearchEvidenceRecord] = [
    ResearchEvidenceRecord(
        hypothesis_id="HYP-001",
        external_factor="Oil market shocks (Supply vs Aggregate Demand vs Precautionary Demand)",
        proposed_mechanism=(
            "Global aggregate demand shocks expand industrial and energy capex, whereas "
            "precautionary/supply oil shocks raise input costs without boosting real industrial demand."
        ),
        target_industry="Oil & Gas; Petrochemicals; Energy-Intensive Manufacturing",
        target_application="Upstream/midstream flow isolation, refinery process control",
        potential_valve_family="Gate; Ball; Control; Safety",
        research_title="Not All Oil Price Shocks Are Alike: Disentangling Demand and Supply Shocks in the Crude Oil Market",
        authors="Lutz Kilian",
        publication_year=2009,
        journal_or_institution="American Economic Review (Vol. 99, No. 3, pp. 1053-1069)",
        doi_or_url="https://doi.org/10.1257/aer.99.3.1053",
        source_type="Peer-Reviewed Journal",
        study_period="1973-2007",
        geographic_scope="Global / United States",
        methodology="Structural Vector Autoregression (SVAR) with recursive identification",
        variables_used="Global crude oil production, global real economic activity (dry cargo freight index), real oil price",
        main_finding=(
            "Oil price increases driven by global aggregate demand shocks have positive/transitory effects on "
            "real activity, whereas oil-market-specific demand shocks depress real activity and raise prices."
        ),
        evidence_strength="HIGH",
        conflicting_findings="Subsequent literature debates exact dry-cargo index detrending (Hamilton 2021).",
        limitations="Macro SVAR identifies aggregate GDP/CPI responses, not valve-specific capex.",
        replication_requirements="Monthly global oil production, Kilian/real activity index, real WTI/Brent price.",
        expected_direction="MIXED (Depends on shock origin)",
        expected_lag="3-18 months",
        independent_validation_status="PEER_REVIEWED_ESTABLISHED",
        bray_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
    ),
    ResearchEvidenceRecord(
        hypothesis_id="HYP-002",
        external_factor="Public infrastructure & water/utility capital expenditure",
        proposed_mechanism=(
            "Public infrastructure investment stimulates construction and utility network buildouts, "
            "raising equipment and piping procurement over multi-quarter horizons."
        ),
        target_industry="Water & Wastewater Utilities; Public Infrastructure; Construction",
        target_application="Water distribution mains, treatment plant isolation and flow control",
        potential_valve_family="Butterfly; Gate; Check; Control",
        research_title="The macroeconomic effects of public investment: Evidence from advanced economies",
        authors="Abdul Abiad, Davide Furceri, Petia Topalova (extending IMF 2014 WEO Ch. 3)",
        publication_year=2016,
        journal_or_institution="Journal of Macroeconomics (Vol. 50, pp. 224-240) / IMF",
        doi_or_url="https://doi.org/10.1016/j.jmacro.2016.07.005",
        source_type="Peer-Reviewed Journal / IMF",
        study_period="1985-2013",
        geographic_scope="17 OECD Advanced Economies",
        methodology="Local Projections (Jorda 2005) using forecast errors of public investment",
        variables_used="Public investment-to-GDP, real GDP, private investment, public debt",
        main_finding=(
            "An unanticipated 1% of GDP increase in public investment raises output by ~0.4% in the same year "
            "and ~1.5% after 4 years, crowding in private investment during slack periods."
        ),
        evidence_strength="HIGH",
        conflicting_findings="Multipliers are smaller during high-employment expansions or when financed by distortionary taxes.",
        limitations="Macro public investment includes non-piping civil infrastructure.",
        replication_requirements="Public construction spending, water/sewer construction series, HS 8481 trade.",
        expected_direction="POSITIVE",
        expected_lag="6-18 months",
        independent_validation_status="PEER_REVIEWED_ESTABLISHED",
        bray_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
    ),
    ResearchEvidenceRecord(
        hypothesis_id="HYP-003",
        external_factor="Import tariffs and trade protectionism",
        proposed_mechanism=(
            "Tariffs pass through completely to domestic import prices, disrupting intermediate input "
            "sourcing, shifting trade toward non-targeted suppliers, and altering order timing."
        ),
        target_industry="Industrial Equipment Distributors; Cross-Border Manufacturing",
        target_application="Imported commodity and industrial valves (HS 8481)",
        potential_valve_family="Gate; Ball; Butterfly; Check",
        research_title="The Impact of the 2018 Tariffs on Prices and Welfare",
        authors="Mary Amiti, Stephen J. Redding, David E. Weinstein",
        publication_year=2019,
        journal_or_institution="Journal of Economic Perspectives (Vol. 33, No. 4, pp. 187-210)",
        doi_or_url="https://doi.org/10.1257/jep.33.4.187",
        source_type="Peer-Reviewed Journal",
        study_period="2017-2018",
        geographic_scope="United States & Trading Partners",
        methodology="Event-study & Difference-in-Differences across HS-10 product-country import varieties",
        variables_used="US Census monthly HS-10 import values, quantities, unit values, tariff schedules",
        main_finding=(
            "Complete pass-through of 2018 tariffs to US domestic import prices, significant reductions in "
            "imported varieties, and supply-chain reorganization."
        ),
        evidence_strength="HIGH",
        conflicting_findings="Long-run domestic substitution elasticity varies by product complexity.",
        limitations="Short-run 2018 window; valve-specific domestic substitution requires Bray ERP sourcing data.",
        replication_requirements="HS 8481 bilateral trade/import price indices and tariff enactment dates.",
        expected_direction="MIXED (Import volume down; domestic/third-country substitution up)",
        expected_lag="-2 to +6 months",
        independent_validation_status="PEER_REVIEWED_ESTABLISHED",
        bray_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
    ),
    ResearchEvidenceRecord(
        hypothesis_id="HYP-004",
        external_factor="Tariff incidence and import variety contraction",
        proposed_mechanism=(
            "Targeted tariff increases reduce targeted import quantities sharply while raising domestic "
            "producer input costs in downstream manufacturing."
        ),
        target_industry="Manufacturing; Industrial Machinery & Components",
        target_application="Imported valve assemblies, actuators, and castings",
        potential_valve_family="Gate; Ball; Butterfly; Control",
        research_title="The Return to Protectionism",
        authors="Pablo D. Fajgelbaum, Pinelopi K. Goldberg, Patrick J. Kennedy, Amit K. Khandelwal",
        publication_year=2020,
        journal_or_institution="The Quarterly Journal of Economics (Vol. 135, No. 1, pp. 1-55)",
        doi_or_url="https://doi.org/10.1093/qje/qjz036",
        source_type="Peer-Reviewed Journal",
        study_period="2017-2019",
        geographic_scope="United States",
        methodology="Triple-difference / Event-study across HS-10 products and countries",
        variables_used="Monthly US import/export values and quantities at HS-10 level, tariff rates",
        main_finding=(
            "Targeted import varieties fell ~31.7% on average with near-complete tariff pass-through to "
            "duty-inclusive import prices."
        ),
        evidence_strength="HIGH",
        conflicting_findings="Retaliatory tariffs simultaneously hurt export-oriented domestic manufacturers.",
        limitations="Aggregate trade response does not separate MRO vs project valve orders.",
        replication_requirements="HS 8481 trade flows and tariff schedules.",
        expected_direction="NEGATIVE (for tariffed imports)",
        expected_lag="0-6 months",
        independent_validation_status="PEER_REVIEWED_ESTABLISHED",
        bray_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
    ),
    ResearchEvidenceRecord(
        hypothesis_id="HYP-005",
        external_factor="Natural disasters and upstream supply-chain disruptions",
        proposed_mechanism=(
            "Localized disasters propagate upstream and downstream through input-output linkages, "
            "reducing output of affected firms and their direct/indirect customers and suppliers."
        ),
        target_industry="Global Manufacturing; Automotive; Industrial Components",
        target_application="Castings, actuators, precision machined valve components",
        potential_valve_family="All Families (via component bottlenecks)",
        research_title="Supply Chain Disruptions: Evidence from the Great East Japan Earthquake",
        authors="Vasco M. Carvalho, Makoto Nirei, Yukiko U. Saito, Alireza Tahbaz-Salehi",
        publication_year=2021,
        journal_or_institution="The Quarterly Journal of Economics (Vol. 136, No. 2, pp. 1255-1321)",
        doi_or_url="https://doi.org/10.1093/qje/qjaa044",
        source_type="Peer-Reviewed Journal",
        study_period="2010-2012",
        geographic_scope="Japan & Global Supply Chains",
        methodology="Difference-in-Differences & Event Study using firm-level supplier-customer network",
        variables_used="Firm-level sales, Tokyo Shoko Research supplier-customer links, disaster zone exposure",
        main_finding=(
            "Disruptions propagated up to 4 degrees of separation in supply networks, reducing annual sales "
            "growth of directly and indirectly exposed firms."
        ),
        evidence_strength="HIGH",
        conflicting_findings="Firms with diversified multi-sourcing recovered substantially faster.",
        limitations="Firm-level Japanese network data is proprietary; public proxies only capture aggregate trade/IP.",
        replication_requirements="Supplier country exposure + shipment/order lead-time data.",
        expected_direction="NEGATIVE (Short-term shipment/supply contraction)",
        expected_lag="0-6 months",
        independent_validation_status="PEER_REVIEWED_ESTABLISHED",
        bray_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
    ),
    ResearchEvidenceRecord(
        hypothesis_id="HYP-006",
        external_factor="Macroeconomic & policy uncertainty shocks",
        proposed_mechanism=(
            "Spikes in economic/policy uncertainty cause firms to pause irreversible capital "
            "expenditure and hiring ('wait-and-see' real options effect), followed by a rebound."
        ),
        target_industry="Capital Goods; Process Industries; EPC Projects",
        target_application="New-project valve packages (FID-dependent)",
        potential_valve_family="Control; Safety; Gate; Ball",
        research_title="The Impact of Uncertainty Shocks",
        authors="Nicholas Bloom",
        publication_year=2009,
        journal_or_institution="Econometrica (Vol. 77, No. 3, pp. 623-685)",
        doi_or_url="https://doi.org/10.3982/ECTA6248",
        source_type="Peer-Reviewed Journal",
        study_period="1962-2008",
        geographic_scope="United States",
        methodology="VAR & Structural Real-Options Simulation",
        variables_used="Stock-market volatility (VXO), Industrial Production, employment",
        main_finding=(
            "Uncertainty shocks generate a rapid drop and rebound in industrial output and investment "
            "over a 3-to-12 month horizon."
        ),
        evidence_strength="HIGH",
        conflicting_findings="MRO replacement demand is far less sensitive to real-options deferral than greenfield capex.",
        limitations="Does not isolate MRO vs greenfield project orders without ERP project flags.",
        replication_requirements="Uncertainty index (VIX/EPU) + Industrial Production / machinery orders.",
        expected_direction="NEGATIVE (Short-term capex pause)",
        expected_lag="1-9 months",
        independent_validation_status="PEER_REVIEWED_ESTABLISHED",
        bray_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
    ),
    ResearchEvidenceRecord(
        hypothesis_id="HYP-007",
        external_factor="Dynamic impulse responses to macro & industrial shocks",
        proposed_mechanism=(
            "Methodological framework for estimating horizon-by-horizon causal impulse responses "
            "without imposing restrictive VAR lag-structure assumptions."
        ),
        target_industry="Cross-Industry Industrial & Macro Validation",
        target_application="Dynamic lag estimation for industrial production and trade responses",
        potential_valve_family="N/A (Econometric Method)",
        research_title="Estimation and Inference of Impulse Responses by Local Projections",
        authors="Oscar Jorda",
        publication_year=2005,
        journal_or_institution="American Economic Review (Vol. 95, No. 1, pp. 161-182)",
        doi_or_url="https://doi.org/10.1257/0002828053828518",
        source_type="Peer-Reviewed Journal",
        study_period="Methodological",
        geographic_scope="General",
        methodology="Local Projections with Newey-West HAC standard errors",
        variables_used="Shock series, lagged controls, horizon-h outcomes",
        main_finding=(
            "Local projections provide consistent, robust impulse response estimates and HAC confidence "
            "bands across horizons h = 0, 1, ..., H."
        ),
        evidence_strength="HIGH",
        conflicting_findings="Small-sample variance can be higher than correctly specified VARs at long horizons.",
        limitations="Requires exogenous or cleanly identified shock series to claim causality.",
        replication_requirements="Time series of identified shock + outcome + controls.",
        expected_direction="Methodological",
        expected_lag="0-24 months",
        independent_validation_status="PEER_REVIEWED_ESTABLISHED",
        bray_validation_status="IMPLEMENTED_IN_CAUSAL_FRAMEWORK",
    ),
]


def get_evidence_dataframe() -> pd.DataFrame:
    return pd.DataFrame([asdict(r) for r in VERIFIED_EVIDENCE_RECORDS])


def export_evidence_registry(parquet_path: Path, markdown_path: Path) -> tuple[Path, Path]:
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)

    df = get_evidence_dataframe()
    df.to_parquet(parquet_path, index=False)

    lines = [
        "# Phase 2 Research Evidence Registry",
        "",
        "> **Strict Provenance Rule:** Every citation below is a verified peer-reviewed or institutional publication with a real DOI. Research findings are strictly separated from empirical estimates produced by this platform.",
        "",
    ]
    for r in VERIFIED_EVIDENCE_RECORDS:
        lines.extend(
            [
                f"## {r.hypothesis_id}: {r.external_factor}",
                f"- **Citation:** {r.authors} ({r.publication_year}). *{r.research_title}*. {r.journal_or_institution}.",
                f"- **DOI / URL:** {r.doi_or_url}",
                f"- **Proposed Mechanism:** {r.proposed_mechanism}",
                f"- **Target Industry & Application:** {r.target_industry} | {r.target_application}",
                f"- **Potentially Relevant Valve Families:** {r.potential_valve_family}",
                f"- **Methodology & Variables:** {r.methodology} ({r.variables_used})",
                f"- **Main Research Finding:** {r.main_finding}",
                f"- **Expected Direction & Lag:** {r.expected_direction} | {r.expected_lag}",
                f"- **Limitations & Conflicting Findings:** {r.limitations} {r.conflicting_findings}",
                f"- **Validation Status:** Independent: `{r.independent_validation_status}` | Bray-Specific: `{r.bray_validation_status}`",
                "",
            ]
        )

    markdown_path.write_text("\n".join(lines), encoding="utf-8")
    return parquet_path, markdown_path
