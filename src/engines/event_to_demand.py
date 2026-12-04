"""Engine A — Event-to-Demand Intelligence.

Starts with an external event/development and produces structured, evidence-backed
demand-impact hypotheses (never automatic causal claims) by linking the event
to the Industrial Driver Taxonomy, Research Evidence Registry, and Knowledge Graph.
"""

from __future__ import annotations

from datetime import datetime, timezone
import pandas as pd

from src.knowledge_graph.valve_kg import query_kg
from src.research.evidence_registry import get_evidence_dataframe
from src.taxonomy.driver_taxonomy import get_taxonomy_dataframe


def analyze_event_to_demand(
    event_title: str,
    event_category: str,
    geography: str,
    announcement_date: str | None = None,
    effective_date: str | None = None,
    source_url: str = "",
) -> dict:
    """Generate structured Event-to-Demand hypotheses and transmission pathways."""
    tax_df = get_taxonomy_dataframe()
    ev_df = get_evidence_dataframe()
    kg_df = query_kg()

    # Match relevant taxonomy drivers & KG edges by keyword overlap
    query_terms = f"{event_title} {event_category}".lower()
    matched_kg = kg_df[
        kg_df.apply(
            lambda r: any(
                tok in f"{r['source_event_type']} {r['transmission_mechanism']} {r['target_industry']}".lower()
                for tok in query_terms.split()
                if len(tok) >= 4
            ),
            axis=1,
        )
    ]
    if matched_kg.empty:
        matched_kg = kg_df.head(3)

    hyp_ids = sorted(
        {
            hid.strip()
            for cell in matched_kg["supporting_hypothesis_ids"].dropna()
            for hid in str(cell).split(";")
            if hid.strip()
        }
    )
    matched_research = ev_df[ev_df["hypothesis_id"].isin(hyp_ids)]

    exposed_industries = sorted(set(matched_kg["target_industry"].tolist()))
    potential_applications = sorted(set(matched_kg["potential_application"].tolist()))
    potential_families = sorted(set(matched_kg["potential_valve_family"].tolist()))
    lag_min = int(matched_kg["expected_lag_min_months"].min())
    lag_max = int(matched_kg["expected_lag_max_months"].max())

    directions = matched_kg["expected_direction"].unique().tolist()
    overall_dir = directions[0] if len(directions) == 1 else "MIXED"

    # Anticipation check if announcement precedes effective date
    anticipation_note = "No separate announcement vs effective date provided."
    if announcement_date and effective_date and announcement_date < effective_date:
        anticipation_note = (
            f"Announcement ({announcement_date}) precedes effective date ({effective_date}); "
            "anticipation/front-loading effects must be tested prior to effective date."
        )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "event_title": event_title,
        "event_category": event_category,
        "geography": geography,
        "source_provenance": source_url or "User / Registry Input",
        "announcement_date": announcement_date,
        "effective_date": effective_date,
        "anticipation_assessment": anticipation_note,
        "exposed_industries": exposed_industries,
        "potential_applications": potential_applications,
        "potential_valve_families": potential_families,
        "expected_direction": overall_dir,
        "expected_lag_months_range": f"{lag_min} to {lag_max} months",
        "transmission_pathways": matched_kg[
            [
                "relationship_id",
                "transmission_mechanism",
                "target_industry",
                "potential_valve_family",
                "expected_direction",
                "expected_lag_min_months",
                "expected_lag_max_months",
                "empirical_validation_status",
            ]
        ].to_dict(orient="records"),
        "supporting_research": matched_research[
            ["hypothesis_id", "authors", "publication_year", "research_title", "doi_or_url", "main_finding"]
        ].to_dict(orient="records"),
        "validation_status": "RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
        "uncertainty_and_limitations": (
            "Output is an evidence-backed hypothesis, not a causal claim. "
            "Actual Bray SKU-level magnitude requires Bray ERP order/shipment history."
        ),
    }
