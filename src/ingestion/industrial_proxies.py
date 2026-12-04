"""Reproducible Ingestion for Pre-Bray Industrial, Construction, Process & HS 8481 Valve Trade Proxies."""

from __future__ import annotations

from io import StringIO
from pathlib import Path
import time
import duckdb
import pandas as pd
import requests

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)

FRED_INDUSTRIAL_SERIES: dict[str, dict[str, str]] = {
    "INDPRO": {"title": "Industrial Production: Total Index", "category": "Macro Industrial", "unit": "Index 2017=100"},
    "IPMAN": {"title": "Industrial Production: Manufacturing (NAICS)", "category": "Manufacturing", "unit": "Index 2017=100"},
    "TCU": {"title": "Capacity Utilization: Total Index", "category": "Manufacturing", "unit": "Percent"},
    "IPG332S": {"title": "Industrial Production: Fabricated Metal Products (NAICS 332)", "category": "Valve Parent Sector", "unit": "Index 2017=100"},
    "IPG325S": {"title": "Industrial Production: Chemicals (NAICS 325)", "category": "Process Industry", "unit": "Index 2017=100"},
    "NEWORDER": {"title": "Manufacturers' New Orders: Nondefense Capital Goods Ex Aircraft", "category": "Capital Goods", "unit": "Millions USD"},
    "PCU332911332911": {"title": "PPI: Industrial Valve Manufacturing (NAICS 332911)", "category": "Valve Industry PPI", "unit": "Index Dec 1982=100"},
    "WPU114902": {"title": "PPI: Industrial & Fluid Power Valves", "category": "Valve Commodity PPI", "unit": "Index 1982=100"},
    "TLWSCONS": {"title": "Total Construction Spending: Water Supply", "category": "Water Infrastructure", "unit": "Millions USD"},
    "TLPBLCONS": {"title": "Total Public Construction Spending", "category": "Public Infrastructure", "unit": "Millions USD"},
    "TLMFGCONS": {"title": "Total Construction Spending: Manufacturing", "category": "Manufacturing Construction", "unit": "Millions USD"},
    "TLNRESCONS": {"title": "Total Construction Spending: Nonresidential", "category": "Nonresidential Construction", "unit": "Millions USD"},
    "PPIACO": {"title": "PPI: All Commodities", "category": "Commodities", "unit": "Index 1982=100"},
    "DCOILWTICO": {"title": "Crude Oil Prices: WTI", "category": "Energy", "unit": "USD/bbl"},
    "DCOILBRENTEU": {"title": "Crude Oil Prices: Brent - Europe", "category": "Energy", "unit": "USD/bbl"},
}

COMTRADE_REPORTERS = {
    "842": "United States",
    "276": "Germany",
    "826": "United Kingdom",
    "392": "Japan",
}


def ingest_fred_industrial_panel(
    out_dir: Path,
    duckdb_path: Path | None = None,
    start_date: str = "2002-01-01",
    force_refresh: bool = False,
) -> pd.DataFrame:
    """Download and cache FRED monthly industrial, construction, and valve PPI series."""
    out_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = out_dir / "fred_industrial_panel.parquet"
    if parquet_path.exists() and not force_refresh:
        logger.info("Loading cached FRED industrial panel: %s", parquet_path)
        return pd.read_parquet(parquet_path)

    frames: list[pd.DataFrame] = []
    for sid, meta in FRED_INDUSTRIAL_SERIES.items():
        url = f"https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}"
        try:
            r = requests.get(url, timeout=30)
            r.raise_for_status()
            df = pd.read_csv(StringIO(r.text))
            df = df.rename(columns={df.columns[0]: "date", df.columns[1]: "value"})
            df["date"] = pd.to_datetime(df["date"], errors="coerce")
            df["value"] = pd.to_numeric(df["value"], errors="coerce")
            df = df.dropna(subset=["date", "value"])
            df = df[df["date"] >= start_date].copy()
            # Resample daily oil series to monthly mean; drop incomplete current calendar month
            monthly = (
                df.set_index("date")["value"]
                .resample("MS")
                .mean()
                .dropna()
                .reset_index()
            )
            current_month_start = pd.Timestamp.now("UTC").tz_localize(None).to_period("M").to_timestamp()
            monthly = monthly[monthly["date"] < current_month_start].copy()

            release_lag = 2 if sid in {"DCOILWTICO", "DCOILBRENTEU"} else 45
            monthly["series_id"] = sid
            monthly["title"] = meta["title"]
            monthly["category"] = meta["category"]
            monthly["unit"] = meta["unit"]
            monthly["release_lag_days"] = release_lag
            monthly["available_as_of_date"] = monthly["date"] + pd.offsets.MonthEnd(0) + pd.Timedelta(days=release_lag)
            monthly["source_url"] = url
            frames.append(monthly)
            logger.info("Ingested FRED %s (%d monthly obs)", sid, len(monthly))
        except Exception as exc:
            logger.warning("Failed FRED %s: %s", sid, exc)

    panel = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
    if not panel.empty:
        panel.to_parquet(parquet_path, index=False)
        if duckdb_path is not None:
            con = duckdb.connect(str(duckdb_path))
            try:
                p_str = str(parquet_path).replace("\\", "/")
                con.execute(f"CREATE OR REPLACE TABLE fred_industrial_panel AS SELECT * FROM read_parquet('{p_str}')")
            finally:
                con.close()
    return panel


def ingest_comtrade_hs8481(
    out_dir: Path,
    duckdb_path: Path | None = None,
    periods: str = "2019,2020,2021,2022,2023",
    force_refresh: bool = False,
) -> pd.DataFrame:
    """Fetch annual HS 8481 (Taps, Cocks, Valves & Similar Appliances) World trade flows from UN Comtrade Public Preview."""
    out_dir.mkdir(parents=True, exist_ok=True)
    parquet_path = out_dir / "comtrade_hs8481_valves.parquet"
    if parquet_path.exists() and not force_refresh:
        logger.info("Loading cached UN Comtrade HS 8481 valve trade: %s", parquet_path)
        return pd.read_parquet(parquet_path)

    rows: list[pd.DataFrame] = []
    for rep_code, rep_name in COMTRADE_REPORTERS.items():
        for yr in [p.strip() for p in periods.split(",") if p.strip()]:
            url = (
                f"https://comtradeapi.un.org/public/v1/preview/C/A/HS"
                f"?reporterCode={rep_code}&period={yr}&cmdCode=8481&flowCode=M"
            )
            try:
                r = requests.get(url, timeout=30)
                r.raise_for_status()
                payload = r.json().get("data", [])
                if payload:
                    df = pd.DataFrame(payload)
                    if "partnerCode" in df.columns:
                        df = df[df["partnerCode"] == 0]
                    keep = [c for c in ["refYear", "reporterCode", "partnerCode", "flowCode", "cmdCode", "primaryValue", "netWgt", "qty"] if c in df.columns]
                    if not df.empty:
                        df = df[keep].copy()
                        df["reporter_name"] = rep_name
                        rows.append(df)
                        logger.info("Ingested UN Comtrade HS 8481 %s %s: %d rows", rep_name, yr, len(df))
            except Exception as exc:
                logger.warning("UN Comtrade HS 8481 fetch failed for %s %s: %s", rep_name, yr, exc)
            time.sleep(1.5)

    combined = pd.concat(rows, ignore_index=True) if rows else pd.DataFrame()
    if not combined.empty:
        combined.to_parquet(parquet_path, index=False)
        if duckdb_path is not None:
            con = duckdb.connect(str(duckdb_path))
            try:
                p_str = str(parquet_path).replace("\\", "/")
                con.execute(f"CREATE OR REPLACE TABLE comtrade_hs8481_valves AS SELECT * FROM read_parquet('{p_str}')")
            finally:
                con.close()
    return combined
