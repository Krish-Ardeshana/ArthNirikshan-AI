"""Parquet and filesystem helper utilities."""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd

logger = logging.getLogger("arthnirikshan.files")


def ensure_dir(path: Path) -> Path:
    """Create directory if it does not exist and return it."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_parquet(df: pd.DataFrame, path: Path) -> Path:
    """Save DataFrame to Parquet using pyarrow engine."""
    ensure_dir(path.parent)
    df.to_parquet(path, engine="pyarrow", index=False)
    size_mb = path.stat().st_size / (1024 ** 2)
    logger.info("Saved Parquet: %s (%d rows x %d cols, %.2f MB)", path.name, len(df), df.shape[1], size_mb)
    return path


def load_parquet(path: Path) -> pd.DataFrame:
    """Load DataFrame from Parquet using pyarrow engine."""
    if not path.exists():
        raise FileNotFoundError(f"Parquet file not found: {path}")
    return pd.read_parquet(path, engine="pyarrow")


def is_resumable_output_valid(path: Path, min_rows: int = 1) -> bool:
    """Check whether an existing Parquet output is readable and non-empty."""
    if not path.exists() or path.stat().st_size == 0:
        return False
    try:
        df = pd.read_parquet(path, engine="pyarrow")
        return len(df) >= min_rows
    except Exception:
        return False
