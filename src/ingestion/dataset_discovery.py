"""Dataset Discovery & Assessment Module.

Evaluates public demand/supply-chain datasets against Bray Demand Intelligence
criteria (SKU count, granularity, sparsity, pricing, cancellations, Chronos-2
suitability, external event alignment, and download reproducibility).
"""

from __future__ import annotations

from dataclasses import dataclass, asdict
from pathlib import Path
import pandas as pd


@dataclass(frozen=True)
class CandidateDatasetProfile:
    dataset_id: str
    name: str
    source: str
    license: str
    access_method: str
    requires_auth: bool
    approx_rows: int
    approx_skus: int
    time_coverage: str
    granularity: str
    has_customer_id: bool
    has_geography: bool
    has_pricing: bool
    has_cancellations: bool
    chronos2_suitability: int  # 1-5
    event_analysis_suitability: int  # 1-5
    reproducibility_score: int  # 1-5
    overall_score: float
    selected_role: str
    notes: str


CANDIDATE_DATASETS: list[CandidateDatasetProfile] = [
    CandidateDatasetProfile(
        dataset_id="uci_online_retail_ii",
        name="UCI Online Retail II",
        source="UCI ML Repository (ID 502)",
        license="CC BY 4.0",
        access_method="Direct HTTP Excel/CSV download",
        requires_auth=False,
        approx_rows=1_067_371,
        approx_skus=4_600,
        time_coverage="2009-12-01 to 2011-12-09 (~106 weeks)",
        granularity="Transaction-level (timestamped)",
        has_customer_id=True,
        has_geography=True,
        has_pricing=True,
        has_cancellations=True,
        chronos2_suitability=5,
        event_analysis_suitability=4,
        reproducibility_score=5,
        overall_score=4.75,
        selected_role="PRIMARY_BENCHMARK",
        notes=(
            "Zero-auth direct download, >1M transactions, 4,600+ SKUs, 38+ countries, "
            "explicit Invoice 'C' cancellations, UnitPrice, and 2009-2011 coverage aligning "
            "with FRED commodity/industrial indices and UK/EU macro events."
        ),
    ),
    CandidateDatasetProfile(
        dataset_id="dataco_supply_chain",
        name="DataCo Smart Supply Chain",
        source="Mendeley Data / Kaggle",
        license="CC BY 4.0",
        access_method="Kaggle API or Mendeley manual/direct",
        requires_auth=True,
        approx_rows=180_519,
        approx_skus=118,
        time_coverage="2015-01-01 to 2018-01-31",
        granularity="Order-level",
        has_customer_id=True,
        has_geography=True,
        has_pricing=True,
        has_cancellations=True,
        chronos2_suitability=3,
        event_analysis_suitability=4,
        reproducibility_score=3,
        overall_score=3.40,
        selected_role="SUPPORTED_SECONDARY",
        notes=(
            "Rich 53-column supply chain schema (Customer Segment, Market, Order Region, "
            "Order Status), but only ~118 distinct products and requires Kaggle auth or manual fetch."
        ),
    ),
    CandidateDatasetProfile(
        dataset_id="historical_product_demand",
        name="Historical Product Demand (Manufacturing)",
        source="Kaggle (felixzhao/product-demand-forecasting)",
        license="Database Contents License (DbCL)",
        access_method="Kaggle API",
        requires_auth=True,
        approx_rows=1_048_575,
        approx_skus=2_160,
        time_coverage="2011-01-08 to 2017-01-09 (core 2012-2016)",
        granularity="Daily",
        has_customer_id=False,
        has_geography=False,
        has_pricing=False,
        has_cancellations=False,
        chronos2_suitability=4,
        event_analysis_suitability=2,
        reproducibility_score=3,
        overall_score=3.20,
        selected_role="SUPPORTED_SECONDARY",
        notes=(
            "Good manufacturing SKU/warehouse volume, but lacks customer, country, pricing, "
            "and cancellation fields; requires Kaggle credentials."
        ),
    ),
    CandidateDatasetProfile(
        dataset_id="m5_forecasting",
        name="M5 Forecasting Competition (Walmart)",
        source="Kaggle Competition",
        license="Competition Rules",
        access_method="Kaggle Competition API (requires rule acceptance)",
        requires_auth=True,
        approx_rows=58_327_370,
        approx_skus=3_049,
        time_coverage="2011-01-29 to 2016-06-19",
        granularity="Daily",
        has_customer_id=False,
        has_geography=True,
        has_pricing=True,
        has_cancellations=False,
        chronos2_suitability=5,
        event_analysis_suitability=3,
        reproducibility_score=2,
        overall_score=3.35,
        selected_role="SUPPORTED_ADAPTER",
        notes=(
            "Gold-standard hierarchical retail benchmark (30,490 store-SKU series), "
            "but gated by Kaggle competition acceptance and US-only retail focus."
        ),
    ),
    CandidateDatasetProfile(
        dataset_id="aerospace_industrial_b2b",
        name="Aerospace / Industrial B2B Public Datasets",
        source="Various academic / synthetic repos",
        license="Varies / Often restricted",
        access_method="Manual / Restricted",
        requires_auth=True,
        approx_rows=50_000,
        approx_skus=200,
        time_coverage="Varies",
        granularity="Monthly / Irregular",
        has_customer_id=False,
        has_geography=False,
        has_pricing=False,
        has_cancellations=False,
        chronos2_suitability=2,
        event_analysis_suitability=2,
        reproducibility_score=1,
        overall_score=1.80,
        selected_role="NOT_SELECTED",
        notes=(
            "Publicly available aerospace/industrial valve datasets are either small synthetic "
            "samples or proprietary; not suitable as a reproducible multi-thousand SKU benchmark."
        ),
    ),
]


def get_assessment_dataframe() -> pd.DataFrame:
    """Return candidate dataset comparison as a DataFrame."""
    return pd.DataFrame([asdict(d) for d in CANDIDATE_DATASETS])


def export_dataset_assessment_report(output_path: Path) -> Path:
    """Write a structured Markdown dataset selection report."""
    df = get_assessment_dataframe()
    lines = [
        "# Dataset Discovery and Selection Report",
        "",
        "## Executive Summary",
        "**Selected Primary Benchmark:** `UCI Online Retail II` (`uci_online_retail_ii`, Score: **4.75 / 5.00**).",
        "",
        "### Why UCI Online Retail II Was Selected",
        "1. **Zero-Authentication Reproducibility:** Directly downloadable from UCI ML Repository (`CC BY 4.0`) without Kaggle credentials.",
        "2. **Scale & Granularity:** >1.06M timestamped transactions across ~4,600+ distinct SKUs, 38+ countries, and ~106 weeks (Dec 2009 – Dec 2011).",
        "3. **Commercial & Quality Realism:** Includes explicit cancellations (`Invoice` starting with `C` and negative quantities), unit prices, and missing customer IDs — matching real ERP data-quality challenges.",
        "4. **Chronos-2 & Event Alignment:** 106-week history supports rolling-origin weekly backtesting, SBC intermittent demand segmentation, and alignment with 2009–2011 FRED macro/commodity series and documented UK/EU economic events.",
        "",
        "## Candidate Dataset Comparison Matrix",
        "",
        df[
            [
                "name",
                "license",
                "requires_auth",
                "approx_rows",
                "approx_skus",
                "time_coverage",
                "has_pricing",
                "has_cancellations",
                "overall_score",
                "selected_role",
            ]
        ].to_markdown(index=False),
        "",
        "## Notes on Secondary & Future Bray ERP Datasets",
        "- `DataCo Smart Supply Chain`, `Historical Product Demand`, and `M5 Forecasting` are supported via configurable column mappings and upload/Kaggle adapters.",
        "- All downstream forecasting, event intelligence, and dashboard modules consume the **Canonical Data Model** (`src/models/canonical.py`), ensuring zero hardcoding to UCI Online Retail II.",
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text("\n".join(lines), encoding="utf-8")
    return output_path
