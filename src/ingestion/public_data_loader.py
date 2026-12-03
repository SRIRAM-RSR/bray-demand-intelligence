"""Public data loader for direct HTTP downloads (UCI Online Retail II, CSV/Parquet)."""

from __future__ import annotations

import hashlib
from pathlib import Path
import time
import pandas as pd
import requests

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def download_file_with_retry(
    url: str,
    dest_path: Path,
    max_retries: int = 3,
    timeout: int = 120,
) -> Path:
    """Download a file from URL with streaming and retry logic."""
    dest_path.parent.mkdir(parents=True, exist_ok=True)
    if dest_path.exists() and dest_path.stat().st_size > 0:
        logger.info("Using cached raw file: %s (%.2f MB)", dest_path, dest_path.stat().st_size / 1e6)
        return dest_path

    last_err: Exception | None = None
    for attempt in range(1, max_retries + 1):
        try:
            logger.info("Downloading %s (attempt %d/%d)...", url, attempt, max_retries)
            with requests.get(url, stream=True, timeout=timeout) as resp:
                resp.raise_for_status()
                tmp_path = dest_path.with_suffix(dest_path.suffix + ".part")
                with open(tmp_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=1024 * 256):
                        if chunk:
                            f.write(chunk)
                tmp_path.replace(dest_path)
            logger.info("Downloaded %s (%.2f MB)", dest_path, dest_path.stat().st_size / 1e6)
            return dest_path
        except Exception as exc:
            last_err = exc
            logger.warning("Download attempt %d failed: %s", attempt, exc)
            time.sleep(2 * attempt)

    raise RuntimeError(f"Failed to download {url} after {max_retries} attempts: {last_err}")


def compute_file_sha256(path: Path) -> str:
    """Compute SHA-256 hash for dataset versioning."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def load_uci_online_retail_ii(raw_dir: Path, url: str) -> tuple[pd.DataFrame, str]:
    """Download and load both sheets of UCI Online Retail II Excel workbook."""
    xlsx_path = raw_dir / "online_retail_II.xlsx"
    download_file_with_retry(url, xlsx_path)
    version_hash = compute_file_sha256(xlsx_path)

    parquet_cache = raw_dir / f"online_retail_II_{version_hash}.parquet"
    if parquet_cache.exists():
        logger.info("Loading cached raw Parquet: %s", parquet_cache)
        return pd.read_parquet(parquet_cache), version_hash

    logger.info("Streaming Excel sheets (read_only=True) from %s...", xlsx_path)
    import openpyxl

    wb = openpyxl.load_workbook(xlsx_path, read_only=True, data_only=True)
    frames: list[pd.DataFrame] = []
    for sheet_name in wb.sheetnames:
        ws = wb[sheet_name]
        rows_iter = ws.iter_rows(values_only=True)
        headers = [str(h).strip() if h is not None else f"col_{i}" for i, h in enumerate(next(rows_iter))]
        data_rows = list(rows_iter)
        df = pd.DataFrame(data_rows, columns=headers)
        df["source_sheet"] = str(sheet_name)
        frames.append(df)
        logger.info("Read sheet '%s': %d rows", sheet_name, len(df))
    wb.close()

    combined = pd.concat(frames, ignore_index=True)
    # Normalize object columns so PyArrow writes cleanly
    for col in ["Invoice", "StockCode", "Description", "Country", "source_sheet"]:
        if col in combined.columns:
            combined[col] = combined[col].astype(str)

    combined.to_parquet(parquet_cache, index=False)
    logger.info("Cached raw UCI Online Retail II (%d rows) to %s", len(combined), parquet_cache)
    return combined, version_hash
