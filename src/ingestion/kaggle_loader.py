"""Optional Kaggle dataset loader with graceful fallback when credentials are absent."""

from __future__ import annotations

import os
from pathlib import Path

from src.utils.logging_utils import get_logger

logger = get_logger(__name__)


def has_kaggle_credentials() -> bool:
    """Check whether Kaggle API credentials exist via env vars or ~/.kaggle/kaggle.json."""
    if os.getenv("KAGGLE_USERNAME") and os.getenv("KAGGLE_KEY"):
        return True
    kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
    return kaggle_json.exists()


def download_kaggle_dataset(dataset_slug: str, dest_dir: Path) -> Path:
    """Download a Kaggle dataset if credentials and kaggle package are available."""
    if not has_kaggle_credentials():
        raise PermissionError(
            f"Kaggle credentials not found for '{dataset_slug}'. "
            "Configure KAGGLE_USERNAME/KAGGLE_KEY in .env or ~/.kaggle/kaggle.json, "
            "or upload the CSV/Excel file manually via Page 9 (Data & Pipeline Operations)."
        )

    try:
        from kaggle.api.kaggle_api_extended import KaggleApi
    except ImportError as exc:
        raise ImportError(
            "The 'kaggle' package is not installed. Install it via `pip install kaggle` "
            "or upload the dataset file manually in the dashboard."
        ) from exc

    dest_dir.mkdir(parents=True, exist_ok=True)
    api = KaggleApi()
    api.authenticate()
    logger.info("Downloading Kaggle dataset '%s' to %s...", dataset_slug, dest_dir)
    api.dataset_download_files(dataset_slug, path=str(dest_dir), unzip=True)
    return dest_dir
