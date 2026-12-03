"""Event Intelligence Engine: Macro/Commodity Series (FRED, World Bank) & Event Extraction."""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
from pathlib import Path
import pandas as pd
import requests

from src.models.canonical import MarketEventRecord
from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


FRED_BASE_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series_id}"


def fetch_fred_series(
    series_map: dict[str, str],
    events_dir: Path,
    start_date: str = "2009-01-01",
    end_date: str = "2026-12-31",
) -> pd.DataFrame:
    """Fetch real macro/commodity time series from FRED CSV endpoints (no API key required)."""
    events_dir.mkdir(parents=True, exist_ok=True)
    cache_path = events_dir / "fred_macro_series.parquet"
    if cache_path.exists():
        logger.info("Loading cached FRED macro series: %s", cache_path)
        return pd.read_parquet(cache_path)

    frames: list[pd.DataFrame] = []
    for series_id, title in series_map.items():
        url = FRED_BASE_URL.format(series_id=series_id)
        try:
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            from io import StringIO
            df = pd.read_csv(StringIO(resp.text))
            date_col = df.columns[0]
            val_col = df.columns[1]
            df = df.rename(columns={date_col: "date", val_col: "value"})
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            df["value"] = pd.to_numeric(df["value"], errors="coerce")
            df = df.dropna(subset=["date", "value"])
            df = df[(df["date"] >= start_date) & (df["date"] <= end_date)].copy()
            df["series_id"] = series_id
            df["series_title"] = title
            df["source_url"] = url
            frames.append(df)
            logger.info("Fetched FRED series %s (%d observations)", series_id, len(df))
        except Exception as exc:
            logger.warning("Failed to fetch FRED series %s: %s", series_id, exc)

    if not frames:
        return pd.DataFrame(columns=["date", "value", "series_id", "series_title", "source_url"])

    combined = pd.concat(frames, ignore_index=True)
    combined.to_parquet(cache_path, index=False)
    return combined


def extract_events_from_fred(fred_df: pd.DataFrame, start_date: str = "2009-12-01", end_date: str = "2011-12-31") -> list[MarketEventRecord]:
    """Detect real commodity & industrial production shock events from FRED series."""
    if fred_df.empty:
        return []

    events: list[MarketEventRecord] = []
    now = datetime.now(timezone.utc)
    sub = fred_df[(fred_df["date"] >= start_date) & (fred_df["date"] <= end_date)].copy()

    for series_id, grp in sub.groupby("series_id"):
        monthly = grp.set_index("date")["value"].resample("ME").mean().dropna()
        pct_chg = monthly.pct_change() * 100.0
        shocks = pct_chg[pct_chg.abs() >= 6.0]

        for dt, chg in shocks.items():
            title_base = grp["series_title"].iloc[0]
            url = grp["source_url"].iloc[0]
            direction = "POSITIVE" if chg > 0 else "NEGATIVE"
            ev_id = hashlib.md5(f"FRED_{series_id}_{dt.date()}".encode()).hexdigest()[:12]
            events.append(
                MarketEventRecord(
                    event_id=f"EVT-{ev_id}",
                    event_title=f"{series_id} Monthly Shock ({chg:+.1f}%): {title_base}",
                    event_description=(
                        f"Observed {chg:+.1f}% month-over-month change in {title_base} "
                        f"(level={monthly.loc[dt]:.2f}) on {dt.date()}."
                    ),
                    event_category="Commodity & Macroeconomic",
                    event_subcategory="Commodity / Industrial Index Shock",
                    source_name="Federal Reserve Economic Data (FRED)",
                    source_url=url,
                    publication_date=dt.date(),
                    occurrence_date=dt.date(),
                    effective_date=dt.date(),
                    ingestion_timestamp=now,
                    geography="Global / United Kingdom / Europe",
                    affected_industries=["Industrial Manufacturing", "Oil & Gas", "Distribution"],
                    affected_commodities=[series_id],
                    event_direction=direction,
                    potential_impact="HIGH" if abs(chg) >= 10.0 else "MEDIUM",
                    confidence_score=0.95,
                    evidence=f"FRED {series_id} monthly average moved {chg:+.2f}% to {monthly.loc[dt]:.2f}.",
                    verification_status="STRUCTURED_SERIES",
                )
            )
    return events


def get_documented_historical_events() -> list[MarketEventRecord]:
    """Verified historical macro/trade/supply-chain events during 2009-2011 with real source URLs."""
    now = datetime.now(timezone.utc)
    raw_events = [
        {
            "event_id": "EVT-UK-VAT-2011",
            "event_title": "UK Standard VAT Rate Increase (17.5% to 20.0%)",
            "event_description": "UK Government raised the standard Value Added Tax (VAT) rate from 17.5% to 20% effective 4 January 2011, impacting UK B2B and retail order timing.",
            "event_category": "Trade & Policy",
            "event_subcategory": "Tax & Fiscal Policy",
            "source_name": "UK Government / HMRC Archive",
            "source_url": "https://www.gov.uk/government/organisations/hm-revenue-customs",
            "publication_date": "2010-06-22",
            "occurrence_date": "2011-01-04",
            "effective_date": "2011-01-04",
            "geography": "United Kingdom",
            "affected_industries": ["Wholesale Distribution", "Retail", "Industrial Supply"],
            "affected_commodities": ["GBP", "Consumer & B2B Goods"],
            "event_direction": "NEGATIVE",
            "potential_impact": "HIGH",
            "confidence_score": 0.98,
            "evidence": "UK June 2010 Emergency Budget enacted VAT increase from 17.5% to 20% effective 2011-01-04.",
        },
        {
            "event_id": "EVT-JP-TOHOKU-2011",
            "event_title": "2011 Japan Tohoku Earthquake & Supply-Chain Disruption",
            "event_description": "Magnitude 9.0 earthquake and tsunami disrupted global manufacturing, electronics, and industrial component supply chains across Europe and Asia.",
            "event_category": "Supply-Chain Disruption",
            "event_subcategory": "Natural Disaster & Port Disruption",
            "source_name": "World Bank / UNCTAD",
            "source_url": "https://www.worldbank.org/",
            "publication_date": "2011-03-11",
            "occurrence_date": "2011-03-11",
            "effective_date": "2011-03-11",
            "geography": "Global",
            "affected_industries": ["Manufacturing", "Automotive", "Industrial Valves & Components"],
            "affected_commodities": ["Steel", "Industrial Components"],
            "event_direction": "NEGATIVE",
            "potential_impact": "HIGH",
            "confidence_score": 0.99,
            "evidence": "2011-03-11 Tohoku earthquake caused widespread factory shutdowns and shipping delays.",
        },
        {
            "event_id": "EVT-OIL-SURGE-2011",
            "event_title": "2011 Crude Oil Price Surge (Brent > $120/bbl)",
            "event_description": "Geopolitical unrest in MENA pushed Brent crude above $120/bbl in Q1-Q2 2011, increasing freight, energy, and petrochemical input costs.",
            "event_category": "Commodity & Macroeconomic",
            "event_subcategory": "Energy & Freight Cost Shock",
            "source_name": "US EIA / FRED (DCOILBRENTEU)",
            "source_url": "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DCOILBRENTEU",
            "publication_date": "2011-02-21",
            "occurrence_date": "2011-02-21",
            "effective_date": "2011-03-01",
            "geography": "Europe",
            "affected_industries": ["Oil & Gas", "Petrochemical", "Freight & Logistics"],
            "affected_commodities": ["DCOILBRENTEU", "DCOILWTICO"],
            "event_direction": "MIXED",
            "potential_impact": "HIGH",
            "confidence_score": 0.97,
            "evidence": "FRED DCOILBRENTEU rose from ~$96/bbl in Jan 2011 to >$123/bbl in Apr 2011.",
        },
        {
            "event_id": "EVT-EU-DEBT-2011",
            "event_title": "Eurozone Sovereign Debt Crisis Industrial Slowdown",
            "event_description": "Escalation of Eurozone sovereign debt stress in mid-2011 tightened credit and slowed European industrial & commercial procurement.",
            "event_category": "Commodity & Macroeconomic",
            "event_subcategory": "Macroeconomic Slowdown",
            "source_name": "European Central Bank / World Bank",
            "source_url": "https://data.worldbank.org/",
            "publication_date": "2011-08-01",
            "occurrence_date": "2011-08-01",
            "effective_date": "2011-08-01",
            "geography": "Europe",
            "affected_industries": ["Industrial Manufacturing", "Construction", "Distribution"],
            "affected_commodities": ["EUR", "PPIACO"],
            "event_direction": "NEGATIVE",
            "potential_impact": "MEDIUM",
            "confidence_score": 0.92,
            "evidence": "Eurozone bond spread widening and PMI contraction starting August 2011.",
        },
    ]

    return [
        MarketEventRecord(
            **{
                **item,
                "publication_date": pd.to_datetime(item["publication_date"]).date(),
                "occurrence_date": pd.to_datetime(item["occurrence_date"]).date(),
                "effective_date": pd.to_datetime(item["effective_date"]).date(),
                "ingestion_timestamp": now,
                "verification_status": "VERIFIED_EXTERNAL",
            }
        )
        for item in raw_events
    ]


def build_event_store(series_map: dict[str, str], events_dir: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run full event ingestion, deduplication, and storage."""
    fred_df = fetch_fred_series(series_map, events_dir)
    fred_events = extract_events_from_fred(fred_df)
    doc_events = get_documented_historical_events()

    all_records = doc_events + fred_events
    events_df = pd.DataFrame([r.model_dump() for r in all_records])
    if not events_df.empty:
        events_df = events_df.drop_duplicates(subset=["event_id"]).sort_values("occurrence_date", ascending=False)

    out_path = events_dir / "market_events.parquet"
    events_df.to_parquet(out_path, index=False)
    logger.info("Saved %d market events to %s", len(events_df), out_path)
    return events_df, fred_df
