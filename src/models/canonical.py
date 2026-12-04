"""Canonical Data Model and Pydantic validation contracts."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field


CANONICAL_COLUMNS: list[str] = [
    "sku_id",
    "product_id",
    "product_family",
    "valve_type",
    "customer_id",
    "customer_industry",
    "order_date",
    "requested_delivery_date",
    "actual_delivery_date",
    "order_quantity",
    "confirmed_quantity",
    "cancellation_quantity",
    "net_demand_quantity",
    "warehouse",
    "region",
    "country",
    "project_id",
    "currency",
    "unit_price",
    "cancellation_status",
    "data_source",
]


class CanonicalDemandRecord(BaseModel):
    """Standardized transaction record across public benchmarks and Bray ERP."""

    sku_id: str = Field(..., min_length=1)
    product_id: str = Field(..., min_length=1)
    product_family: str = "UNSPECIFIED"
    valve_type: str | None = None
    customer_id: str | None = None
    customer_industry: str | None = None
    order_date: date
    requested_delivery_date: date | None = None
    actual_delivery_date: date | None = None
    order_quantity: float
    confirmed_quantity: float | None = None
    cancellation_quantity: float | None = 0.0
    net_demand_quantity: float
    warehouse: str | None = "DEFAULT"
    region: str | None = None
    country: str | None = None
    project_id: str | None = None
    currency: str | None = "USD"
    unit_price: float | None = None
    cancellation_status: Literal["ACTIVE", "CANCELLED", "RETURN", "CORRECTION"] = "ACTIVE"
    data_source: str


class DataQualityReport(BaseModel):
    """Structured data-quality audit report generated during Bronze -> Silver."""

    run_id: str
    dataset_version: str
    data_source: str
    executed_at: datetime
    total_raw_rows: int
    valid_silver_rows: int
    dropped_missing_sku: int = 0
    dropped_invalid_date: int = 0
    dropped_duplicate_rows: int = 0
    cancelled_or_negative_rows: int = 0
    missing_customer_id_rows: int = 0
    missing_unit_price_rows: int = 0
    outlier_rows_flagged: int = 0
    date_min: str | None = None
    date_max: str | None = None
    distinct_skus: int = 0
    distinct_countries: int = 0
    cancellation_policy: str = "net_demand_non_negative"


CausalEvidenceStatus = Literal[
    "CAUSAL_EVIDENCE_SUPPORTED",
    "ASSOCIATION_ONLY",
    "RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED",
    "EMPIRICALLY_INCONCLUSIVE",
    "NO_DETECTABLE_EFFECT",
    "INSUFFICIENT_DATA",
    "IDENTIFICATION_FAILED",
]

EventLifecycleType = Literal[
    "UNEXPECTED_SHOCK",
    "ANNOUNCED_FUTURE",
    "ANTICIPATED_POLICY",
    "IMPLEMENTED_POLICY",
    "CANCELLED_POSTPONED",
    "GRADUAL_TREND",
]


class MarketEventRecord(BaseModel):
    """Structured market event schema with full lifecycle dates and mandatory source evidence."""

    event_id: str
    event_title: str
    event_description: str
    event_category: Literal[
        "Trade & Policy",
        "Infrastructure & Industrial",
        "Commodity & Macroeconomic",
        "Supply-Chain Disruption",
        "Industry & Company",
    ]
    event_subcategory: str
    driver_id: str | None = None
    event_lifecycle_type: EventLifecycleType = "IMPLEMENTED_POLICY"
    event_status: Literal["ACTIVE", "RESOLVED", "PENDING_IMPLEMENTATION", "CANCELLED"] = "ACTIVE"
    source_name: str
    source_url: str
    source_reliability: Literal["OFFICIAL_STATISTICAL", "PEER_REVIEWED", "INSTITUTIONAL", "NEWS_SECONDARY"] = "INSTITUTIONAL"
    discovery_date: date | None = None
    publication_date: date
    announcement_date: date | None = None
    enactment_date: date | None = None
    occurrence_date: date
    effective_date: date | None = None
    expected_implementation_date: date | None = None
    actual_implementation_date: date | None = None
    resolution_date: date | None = None
    ingestion_timestamp: datetime
    geography: str
    affected_industries: list[str] = Field(default_factory=list)
    affected_commodities: list[str] = Field(default_factory=list)
    affected_customers: list[str] = Field(default_factory=list)
    event_magnitude: str | None = None
    event_direction: Literal["POSITIVE", "NEGATIVE", "MIXED", "NEUTRAL"]
    potential_impact: Literal["HIGH", "MEDIUM", "LOW"]
    confidence_score: float = Field(ge=0.0, le=1.0)
    uncertainty_note: str | None = None
    evidence: str
    related_event_ids: list[str] = Field(default_factory=list)
    verification_status: Literal["VERIFIED_EXTERNAL", "STRUCTURED_SERIES", "USER_DEFINED"] = "VERIFIED_EXTERNAL"
