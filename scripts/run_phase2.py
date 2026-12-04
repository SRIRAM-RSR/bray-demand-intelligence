"""Phase 2 End-to-End Reproducible Runner.

Generates:
1. Industrial Valve Driver Taxonomy (data/research/driver_taxonomy.parquet)
2. Research Evidence Registry (data/research/evidence_registry.parquet + docs/PHASE2_RESEARCH_EVIDENCE.md)
3. Industrial Valve Demand Knowledge Graph (data/knowledge_graph/kg_relationships.parquet + DuckDB)
4. FRED Industrial Panel & UN Comtrade HS 8481 Valve Trade Proxies
5. Oil Shock Decomposition (data/events/oil_market_shocks.parquet)
6. Three Pre-Bray Causal Validation Pilots + BH-FDR Reports
7. Extended Event Prediction & Validation Register
"""

from __future__ import annotations

from pathlib import Path
import sys
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import load_settings
from src.event_intelligence.oil_shocks import build_oil_shock_decomposition
from src.ingestion.industrial_proxies import ingest_comtrade_hs8481, ingest_fred_industrial_panel
from src.knowledge_graph.valve_kg import export_knowledge_graph
from src.monitoring.event_validation import build_event_prediction_register
from src.pilots.pre_bray_pilots import run_all_pilots
from src.research.evidence_registry import export_evidence_registry
from src.taxonomy.driver_taxonomy import export_taxonomy_parquet
from src.utils.logging_utils import get_logger

logger = get_logger("bray.phase2")


def main() -> None:
    settings = load_settings()
    db_path = settings.paths.duckdb_path

    # 1. Taxonomy, Research Registry & Knowledge Graph
    export_taxonomy_parquet(settings.paths.data_dir / "research/driver_taxonomy.parquet")
    export_evidence_registry(
        settings.paths.data_dir / "research/evidence_registry.parquet",
        PROJECT_ROOT / "docs/PHASE2_RESEARCH_EVIDENCE.md",
    )
    export_knowledge_graph(settings.paths.data_dir / "knowledge_graph/kg_relationships.parquet", db_path)

    # 2. Industrial Proxies & Oil Shock Decomposition
    ind_dir = settings.paths.data_dir / "industrial_proxies"
    fred = ingest_fred_industrial_panel(ind_dir, db_path)
    ingest_comtrade_hs8481(ind_dir, db_path)
    build_oil_shock_decomposition(fred, settings.paths.events_dir / "oil_market_shocks.parquet")

    # 3. Pre-Bray Validation Pilots
    run_all_pilots(
        ind_dir / "fred_industrial_panel.parquet",
        ind_dir / "comtrade_hs8481_valves.parquet",
        settings.paths.reports_dir,
        ind_dir,
    )

    # 4. Refresh Extended Event Prediction Register if benchmark weekly demand exists
    weekly_p = settings.paths.gold_dir / "weekly_sku_demand.parquet"
    events_p = settings.paths.events_dir / "market_events.parquet"
    if weekly_p.exists() and events_p.exists():
        weekly_df = pd.read_parquet(weekly_p)
        events_df = pd.read_parquet(events_p)
        build_event_prediction_register(events_df, weekly_df, settings.paths.events_dir)

    logger.info("Phase 2 reproducible pipeline complete.")


if __name__ == "__main__":
    main()
