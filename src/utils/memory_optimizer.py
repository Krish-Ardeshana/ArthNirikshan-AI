"""Memory optimization, safe division, and chunked CSV reading utilities."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Iterable, Iterator

import numpy as np
import pandas as pd

logger = logging.getLogger("arthnirikshan.memory")


def get_memory_usage_mb(df: pd.DataFrame) -> float:
    """Return DataFrame memory usage in megabytes."""
    return float(df.memory_usage(deep=True).sum() / (1024 ** 2))


def safe_divide(
    numerator: pd.Series | np.ndarray | float,
    denominator: pd.Series | np.ndarray | float,
    fill_value: float = np.nan,
) -> pd.Series | np.ndarray:
    """Divide numerator by denominator safely, replacing 0/NaN denominators and inf with fill_value."""
    if isinstance(numerator, pd.Series) or isinstance(denominator, pd.Series):
        num = pd.Series(numerator, dtype="float64") if not isinstance(numerator, pd.Series) else numerator.astype("float64")
        den = pd.Series(denominator, dtype="float64") if not isinstance(denominator, pd.Series) else denominator.astype("float64")
        valid = den.notna() & (den != 0) & np.isfinite(den)
        result = pd.Series(fill_value, index=num.index if len(num) >= len(den) else den.index, dtype="float64")
        result.loc[valid] = num.loc[valid] / den.loc[valid]
        result = result.replace([np.inf, -np.inf], fill_value)
        return result

    num_arr = np.asarray(numerator, dtype="float64")
    den_arr = np.asarray(denominator, dtype="float64")
    valid = np.isfinite(den_arr) & (den_arr != 0)
    out = np.full(np.broadcast_shapes(num_arr.shape, den_arr.shape), fill_value, dtype="float64")
    np.divide(num_arr, den_arr, out=out, where=valid)
    out[~np.isfinite(out)] = fill_value
    return out


def optimize_dataframe_dtypes(
    df: pd.DataFrame,
    exclude_cols: Iterable[str] | None = None,
    convert_object_to_category: bool = False,
    inplace: bool = False,
) -> pd.DataFrame:
    """Safely downcast numeric columns to reduce RAM footprint."""
    target_df = df if inplace else df.copy()
    exclude = set(exclude_cols or [])
    before_mb = get_memory_usage_mb(target_df)

    for col in target_df.columns:
        if col in exclude:
            continue
        col_dtype = target_df[col].dtype

        if pd.api.types.is_integer_dtype(col_dtype):
            c_min = target_df[col].min()
            c_max = target_df[col].max()
            if pd.isna(c_min) or pd.isna(c_max):
                continue
            if c_min >= np.iinfo(np.int8).min and c_max <= np.iinfo(np.int8).max:
                target_df[col] = target_df[col].astype(np.int8)
            elif c_min >= np.iinfo(np.int16).min and c_max <= np.iinfo(np.int16).max:
                target_df[col] = target_df[col].astype(np.int16)
            elif c_min >= np.iinfo(np.int32).min and c_max <= np.iinfo(np.int32).max:
                target_df[col] = target_df[col].astype(np.int32)
        elif pd.api.types.is_float_dtype(col_dtype):
            c_min = target_df[col].min()
            c_max = target_df[col].max()
            if pd.isna(c_min) or pd.isna(c_max):
                target_df[col] = target_df[col].astype(np.float32)
            elif c_min >= np.finfo(np.float32).min and c_max <= np.finfo(np.float32).max:
                target_df[col] = target_df[col].astype(np.float32)
        elif convert_object_to_category and (
            pd.api.types.is_object_dtype(col_dtype) or pd.api.types.is_string_dtype(col_dtype)
        ):
            n_unique = target_df[col].nunique(dropna=True)
            if len(target_df) > 0 and (n_unique / len(target_df)) < 0.5:
                target_df[col] = target_df[col].astype("category")

    after_mb = get_memory_usage_mb(target_df)
    if before_mb > 0:
        reduction = (1.0 - after_mb / before_mb) * 100.0
        logger.debug("Memory optimized: %.2f MB -> %.2f MB (%.1f%% reduction)", before_mb, after_mb, reduction)
    return target_df


def read_csv_in_chunks(
    file_path: Path,
    chunksize: int = 250_000,
    usecols: list[str] | None = None,
    dtype: dict[str, str] | None = None,
) -> Iterator[pd.DataFrame]:
    """Read a CSV file in chunks, falling back to latin1 if utf-8 decoding fails."""
    try:
        reader = pd.read_csv(
            file_path,
            chunksize=chunksize,
            usecols=usecols,
            dtype=dtype,
            low_memory=False,
        )
        yield from reader
    except UnicodeDecodeError:
        reader = pd.read_csv(
            file_path,
            chunksize=chunksize,
            usecols=usecols,
            dtype=dtype,
            encoding="latin1",
            low_memory=False,
        )
        yield from reader
