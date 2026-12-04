"""Industrial Valve Demand Knowledge Graph.

Models many-to-many structured hypotheses linking:
External Event -> Economic/Operational Mechanism -> Industry Response ->
Project/Infrastructure Activity -> Equipment Procurement -> Customer Industry ->
Valve Application -> Valve Family -> Valve Type.

Note: Direct SKU links are intentionally omitted until Bray ERP product-hierarchy
metadata is connected. This graph represents structured hypotheses, not causal proof.
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import duckdb
import pandas as pd


@dataclass(frozen=True)
class KnowledgeGraphEdge:
    relationship_id: str
    source_event_type: str
    driver_id: str
    transmission_mechanism: str
    industry_response: str
    project_activity: str
    equipment_procurement: str
    target_industry: str
    potential_application: str
    potential_valve_family: str
    potential_valve_type: str
    expected_direction: str
    expected_lag_min_months: int
    expected_lag_max_months: int
    geographic_exposure: str
    supporting_hypothesis_ids: str
    evidence_strength: str
    research_validation_status: str
    empirical_validation_status: str
    known_limitations: str


INITIAL_KG_EDGES: list[KnowledgeGraphEdge] = [
    KnowledgeGraphEdge(
        relationship_id="KG-001",
        source_event_type="Public Water & Wastewater Infrastructure Spending",
        driver_id="DRV-C1",
        transmission_mechanism="Public capital expenditure -> municipal utility tender awards -> civil & piping construction",
        industry_response="Utility capex expansion",
        project_activity="Treatment plant upgrades & transmission mains",
        equipment_procurement="EPC large-diameter valve packages",
        target_industry="Water & Wastewater",
        potential_application="Large-diameter isolation & backflow prevention",
        potential_valve_family="Butterfly",
        potential_valve_type="Resilient-Seated / High-Performance Butterfly",
        expected_direction="POSITIVE",
        expected_lag_min_months=6,
        expected_lag_max_months=18,
        geographic_exposure="National / Municipal",
        supporting_hypothesis_ids="HYP-002",
        evidence_strength="HIGH",
        research_validation_status="PEER_REVIEWED_ESTABLISHED",
        empirical_validation_status="NO_DETECTABLE_EFFECT",
        known_limitations="Pilot 1a HAC-ITS failed placebo; Pilot 1b LP on Valve PPI showed no detectable effect (p=0.993). Bray ERP project_id needed.",
    ),
    KnowledgeGraphEdge(
        relationship_id="KG-002",
        source_event_type="Public Water & Wastewater Infrastructure Spending",
        driver_id="DRV-C1",
        transmission_mechanism="Municipal water tender awards -> pump-station & distribution main buildout",
        industry_response="Utility capex expansion",
        project_activity="Pump stations & desalination intake",
        equipment_procurement="Non-return & isolation valve procurement",
        target_industry="Water & Wastewater",
        potential_application="Pump discharge check & main isolation",
        potential_valve_family="Check",
        potential_valve_type="Swing / Dual-Plate Check Valve",
        expected_direction="POSITIVE",
        expected_lag_min_months=6,
        expected_lag_max_months=18,
        geographic_exposure="National / Municipal",
        supporting_hypothesis_ids="HYP-002",
        evidence_strength="HIGH",
        research_validation_status="PEER_REVIEWED_ESTABLISHED",
        empirical_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
        known_limitations="Valve-family split cannot be tested without Bray ERP valve_type data.",
    ),
    KnowledgeGraphEdge(
        relationship_id="KG-003",
        source_event_type="Global Aggregate Demand Expansion (Oil/Industrial)",
        driver_id="DRV-B1",
        transmission_mechanism="Global industrial demand -> higher refinery utilisation & midstream FIDs -> process/pipeline procurement",
        industry_response="Capex & turnaround acceleration",
        project_activity="Refinery debottlenecking & pipeline expansion",
        equipment_procurement="High-pressure isolation & control valve packages",
        target_industry="Oil & Gas / Refining",
        potential_application="High-pressure pipeline isolation & ESD",
        potential_valve_family="Ball",
        potential_valve_type="Trunnion-Mounted Ball Valve",
        expected_direction="POSITIVE",
        expected_lag_min_months=6,
        expected_lag_max_months=18,
        geographic_exposure="Oil-Producing & Refining Hubs",
        supporting_hypothesis_ids="HYP-001",
        evidence_strength="HIGH",
        research_validation_status="PEER_REVIEWED_ESTABLISHED",
        empirical_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
        known_limitations="Raw Brent/WTI movements must be decomposed from supply shocks (Kilian 2009).",
    ),
    KnowledgeGraphEdge(
        relationship_id="KG-004",
        source_event_type="Oil Supply / Precautionary Shock",
        driver_id="DRV-B1",
        transmission_mechanism="Precautionary oil price spike -> higher energy/feedstock costs -> downstream petrochemical margin compression",
        industry_response="Downstream capex deferral",
        project_activity="Postponement of non-essential plant expansions",
        equipment_procurement="Deferred new-project orders; MRO maintained",
        target_industry="Chemicals & Petrochemicals",
        potential_application="Process control & corrosive isolation",
        potential_valve_family="Control",
        potential_valve_type="Severe-Service Control Valve",
        expected_direction="NEGATIVE",
        expected_lag_min_months=3,
        expected_lag_max_months=12,
        geographic_exposure="Oil-Importing Industrial Economies",
        supporting_hypothesis_ids="HYP-001; HYP-006",
        evidence_strength="MEDIUM",
        research_validation_status="PEER_REVIEWED_ESTABLISHED",
        empirical_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
        known_limitations="Competing effect: upstream oil producers may simultaneously increase capex.",
    ),
    KnowledgeGraphEdge(
        relationship_id="KG-005",
        source_event_type="Manufacturing Output & Capacity Utilisation Expansion",
        driver_id="DRV-A1",
        transmission_mechanism="Industrial capacity utilisation >80% -> plant modernisation & process-control retrofits",
        industry_response="Process automation & MRO spend",
        project_activity="Line expansions & steam/utility upgrades",
        equipment_procurement="Automated on/off & modulating valve orders",
        target_industry="Process & Discrete Manufacturing",
        potential_application="Steam, compressed air & process-line automation",
        potential_valve_family="Control",
        potential_valve_type="Pneumatic / Electric Actuated Control & Ball",
        expected_direction="POSITIVE",
        expected_lag_min_months=1,
        expected_lag_max_months=9,
        geographic_exposure="Industrialised Economies",
        supporting_hypothesis_ids="HYP-007",
        evidence_strength="HIGH",
        research_validation_status="PEER_REVIEWED_ESTABLISHED",
        empirical_validation_status="ASSOCIATION_ONLY",
        known_limitations="Industrial production proxies aggregate activity rather than Bray purchase orders.",
    ),
    KnowledgeGraphEdge(
        relationship_id="KG-006",
        source_event_type="Import Tariff Increase on Industrial Equipment",
        driver_id="DRV-F1",
        transmission_mechanism="Tariff announcement -> pre-enactment stockpiling -> post-enactment import contraction & domestic substitution",
        industry_response="Sourcing shift & order-timing distortion",
        project_activity="Inventory front-loading then supplier re-qualification",
        equipment_procurement="Shift from tariffed import SKUs to domestic/third-country SKUs",
        target_industry="Industrial Distributors & EPCs",
        potential_application="Commodity & general-service isolation",
        potential_valve_family="Gate",
        potential_valve_type="Carbon/Stainless Gate & Ball Valves",
        expected_direction="MIXED",
        expected_lag_min_months=-2,
        expected_lag_max_months=6,
        geographic_exposure="Tariff-Enacting & Targeted Exporting Countries",
        supporting_hypothesis_ids="HYP-003; HYP-004",
        evidence_strength="HIGH",
        research_validation_status="PEER_REVIEWED_ESTABLISHED",
        empirical_validation_status="EMPIRICALLY_INCONCLUSIVE",
        known_limitations="HS 8481 aggregate trade captures total imports, not Bray's domestic vs imported share.",
    ),
    KnowledgeGraphEdge(
        relationship_id="KG-007",
        source_event_type="Upstream Supply-Chain / Natural Disaster Disruption",
        driver_id="DRV-G1",
        transmission_mechanism="Factory/port shutdown -> foundry casting & actuator bottlenecks -> shipment delays & backup orders",
        industry_response="Lead-time elongation & dual-sourcing",
        project_activity="Project commissioning delays",
        equipment_procurement="Delayed deliveries / emergency MRO substitution",
        target_industry="Global Manufacturing & Energy",
        potential_application="Safety-critical & actuated valve assemblies",
        potential_valve_family="Safety",
        potential_valve_type="Safety Relief & Actuated Valves",
        expected_direction="MIXED",
        expected_lag_min_months=0,
        expected_lag_max_months=6,
        geographic_exposure="Affected Corridor & Global Customers",
        supporting_hypothesis_ids="HYP-005",
        evidence_strength="HIGH",
        research_validation_status="PEER_REVIEWED_ESTABLISHED",
        empirical_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
        known_limitations="Requires Bray ERP supplier, lead-time, and cancellation_status fields.",
    ),
    KnowledgeGraphEdge(
        relationship_id="KG-008",
        source_event_type="Macroeconomic / Policy Uncertainty Spike",
        driver_id="DRV-F1",
        transmission_mechanism="Uncertainty spike -> real-options 'wait-and-see' pause on irreversible capex -> deferred EPC FIDs",
        industry_response="Greenfield capex deferral; MRO resilient",
        project_activity="FID postponement in petrochemicals & power",
        equipment_procurement="Drop in project-package orders; MRO unaffected",
        target_industry="Capital Goods & Process Industries",
        potential_application="Greenfield project valve packages",
        potential_valve_family="Control",
        potential_valve_type="Engineered Control & Severe-Service Valves",
        expected_direction="NEGATIVE",
        expected_lag_min_months=1,
        expected_lag_max_months=9,
        geographic_exposure="Global / Policy-Affected Region",
        supporting_hypothesis_ids="HYP-006",
        evidence_strength="HIGH",
        research_validation_status="PEER_REVIEWED_ESTABLISHED",
        empirical_validation_status="RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
        known_limitations="MRO vs project distinction requires Bray ERP mro_vs_project field.",
    ),
]


def get_kg_dataframe() -> pd.DataFrame:
    return pd.DataFrame([asdict(e) for e in INITIAL_KG_EDGES])


def export_knowledge_graph(parquet_path: Path, duckdb_path: Path | None = None) -> Path:
    parquet_path.parent.mkdir(parents=True, exist_ok=True)
    df = get_kg_dataframe()
    df.to_parquet(parquet_path, index=False)

    if duckdb_path is not None:
        con = duckdb.connect(str(duckdb_path))
        try:
            p_str = str(parquet_path).replace("\\", "/")
            con.execute(f"CREATE OR REPLACE TABLE valve_demand_kg AS SELECT * FROM read_parquet('{p_str}')")
        finally:
            con.close()
    return parquet_path


def query_kg(
    event_type_query: str | None = None,
    industry_query: str | None = None,
    valve_family: str | None = None,
) -> pd.DataFrame:
    df = get_kg_dataframe()
    if event_type_query:
        mask = df["source_event_type"].str.contains(event_type_query, case=False, na=False) | df["transmission_mechanism"].str.contains(event_type_query, case=False, na=False)
        df = df[mask]
    if industry_query:
        df = df[df["target_industry"].str.contains(industry_query, case=False, na=False)]
    if valve_family and valve_family != "All":
        df = df[df["potential_valve_family"].str.contains(valve_family, case=False, na=False)]
    return df.reset_index(drop=True)
