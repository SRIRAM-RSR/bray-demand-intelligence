"""Phase 2 Automated Tests: Causal Estimators (on synthetic known-effect data),
Multiple Testing, Event Lifecycle, Engine A/B, Research Provenance & ERP Contract.

Note: Synthetic data here is strictly for software unit-testing of estimators,
never as business evidence.
"""

from __future__ import annotations

from datetime import datetime, timezone
import numpy as np
import pandas as pd

from src.causal_inference.estimators import (
    benjamini_hochberg_fdr,
    run_dynamic_event_study,
    run_hac_its,
    run_local_projections,
    run_panel_did,
    run_synthetic_control,
)
from src.engines.demand_to_event import discover_competing_explanations
from src.engines.event_to_demand import analyze_event_to_demand
from src.ingestion.erp_adapter import ERPAdapter, get_erp_integration_spec
from src.models.canonical import MarketEventRecord
from src.research.evidence_registry import VERIFIED_EVIDENCE_RECORDS


def test_simulated_hac_its_recovers_known_level_shift():
    rng = np.random.default_rng(42)
    dates = pd.date_range("2020-01-01", periods=60, freq="MS")
    y = 100.0 + 0.5 * np.arange(60) + rng.normal(0, 0.5, 60)
    y[40:] += 25.0  # Known +25 level shift at index 40
    df = pd.DataFrame({"date": dates, "y": y})

    res = run_hac_its(df, "date", "y", dates[40], add_seasonality=False)
    assert abs(res["estimated_effect"] - 25.0) < 3.0
    assert res["p_value"] < 0.01
    assert res["validation_status"] == "ASSOCIATION_ONLY"


def test_simulated_panel_did_and_event_study():
    rng = np.random.default_rng(123)
    units = ["U1", "U2", "U3", "U4", "U5"]
    times = list(range(2015, 2025))
    rows = []
    for u in units:
        u_fe = {"U1": 10, "U2": 20, "U3": 30, "U4": 40, "U5": 50}[u]
        for t in times:
            treat_eff = 15.0 if (u == "U1" and t >= 2020) else 0.0
            rows.append({"unit": u, "year": t, "y": u_fe + 2.0 * (t - 2015) + treat_eff + rng.normal(0, 0.5)})
    panel = pd.DataFrame(rows)

    did = run_panel_did(panel, "unit", "year", "y", ["U1"], 2020)
    assert abs(did["estimated_effect"] - 15.0) < 1.5
    assert did["p_value"] < 0.01
    assert did["pre_trend_p_value"] > 0.05

    es = run_dynamic_event_study(panel, "unit", "year", "y", ["U1"], 2020, min_rel=-3, max_rel=3)
    assert not es.empty
    assert abs(es.loc[es["rel_time"] == 1, "coef"].iloc[0] - 15.0) < 1.5


def test_simulated_synthetic_control_and_local_projections():
    rng = np.random.default_rng(11)
    times = list(range(1, 16))
    rows = []
    d1 = np.linspace(10, 20, 15)
    d2 = np.linspace(20, 10, 15)
    d3 = np.full(15, 15.0)
    target = 0.5 * d1 + 0.5 * d2
    target[10:] += 10.0
    for i, t in enumerate(times):
        rows.extend([
            {"unit": "T", "t": t, "y": float(target[i])},
            {"unit": "D1", "t": t, "y": float(d1[i])},
            {"unit": "D2", "t": t, "y": float(d2[i])},
            {"unit": "D3", "t": t, "y": float(d3[i])},
        ])
    scm = run_synthetic_control(pd.DataFrame(rows), "unit", "t", "y", "T", 11)
    assert scm["pre_rmspe"] < 0.1
    assert abs(scm["post_mean_gap"] - 10.0) < 1.0

    # Local projections
    n = 80
    shock = rng.normal(0, 1, n)
    y_lp = np.zeros(n)
    for t in range(2, n):
        y_lp[t] = y_lp[t - 1] + 2.0 * shock[t - 1] + rng.normal(0, 0.2)
    lp_df = pd.DataFrame({"date": pd.date_range("2015-01-01", periods=n, freq="MS"), "y": y_lp, "shock": shock})
    lp_res = run_local_projections(lp_df, "date", "y", "shock", max_horizon=3, n_lags=2)
    assert abs(lp_res.loc[lp_res["horizon"] == 1, "impulse_response"].iloc[0] - 2.0) < 0.5


def test_benjamini_hochberg_fdr_and_engines():
    rej, adj = benjamini_hochberg_fdr([0.001, 0.04, 0.50, 0.80], alpha=0.05)
    assert rej[0] is True
    assert rej[2] is False
    assert adj[0] <= adj[1] <= adj[2] <= adj[3]

    e2d = analyze_event_to_demand(
        "Import Tariff Increase on Industrial Valves",
        "Trade & Policy",
        "United States",
        announcement_date="2018-03-01",
        effective_date="2018-07-06",
    )
    assert "anticipation" in e2d["anticipation_assessment"].lower()
    assert e2d["validation_status"] == "RESEARCH_SUPPORTED_NOT_EMPIRICALLY_VALIDATED"

    dates = pd.date_range("2020-01-01", periods=20, freq="MS")
    s_df = pd.DataFrame({"date": dates, "val": [100.0] * 14 + [160.0] * 6})
    ev_df = pd.DataFrame([{"event_id": "E1", "event_title": "Test Policy", "event_category": "Trade & Policy", "occurrence_date": "2021-01-15", "geography": "US", "event_direction": "POSITIVE", "source_url": "https://example.org"}])
    d2e = discover_competing_explanations(s_df, "date", "val", ev_df)
    assert d2e["sufficient_data"] is True
    assert len(d2e["alternative_non_event_explanations"]) >= 2


def test_research_provenance_lifecycle_and_erp_spec():
    for rec in VERIFIED_EVIDENCE_RECORDS:
        assert rec.doi_or_url.startswith("https://")
        assert len(rec.authors) > 3
        assert rec.publication_year >= 1980

    ev = MarketEventRecord(
        event_id="EVT-TEST-1",
        event_title="Announced Tariff",
        event_description="Test lifecycle",
        event_category="Trade & Policy",
        event_subcategory="Tariffs",
        event_lifecycle_type="ANNOUNCED_FUTURE",
        source_name="Test",
        source_url="https://example.org",
        publication_date="2024-01-01",
        announcement_date="2024-01-01",
        effective_date="2024-06-01",
        occurrence_date="2024-01-01",
        ingestion_timestamp=datetime.now(timezone.utc),
        geography="US",
        event_direction="MIXED",
        potential_impact="HIGH",
        confidence_score=0.9,
        evidence="Test",
    )
    assert ev.announcement_date < ev.effective_date

    spec = get_erp_integration_spec()
    assert "valve_application" in spec["optional_industrial_fields"]
    assert "mro_vs_new_project" in spec["optional_industrial_fields"]
