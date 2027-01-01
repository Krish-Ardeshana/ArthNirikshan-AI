"""Bureau balance processing for ArthNirikshan AI.

Aggregates monthly bureau_balance records by SK_ID_BUREAU in chunks,
merges with bureau SK_ID_CURR mapping, and aggregates to applicant level.
"""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from config import DEFAULT_CHUNKSIZE
from utils.memory_optimizer import optimize_dataframe_dtypes, read_csv_in_chunks, safe_divide

logger = logging.getLogger("arthnirikshan.bureau_balance")

STATUS_VALUES = ["0", "1", "2", "3", "4", "5", "C", "X"]
DPD_STATUSES = ["1", "2", "3", "4", "5"]


def aggregate_bureau_balance_chunk(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize a bureau_balance chunk at SK_ID_BUREAU level for associative reduction."""
    work = df[["SK_ID_BUREAU", "MONTHS_BALANCE", "STATUS"]].copy()
    work["STATUS"] = work["STATUS"].astype(str)

    for st in STATUS_VALUES:
        work[f"_st_{st}"] = (work["STATUS"] == st).astype(np.int32)
    work["_st_dpd"] = work["STATUS"].isin(DPD_STATUSES).astype(np.int32)

    agg_spec: dict[str, tuple[str, str]] = {
        "BB_MONTHS_COUNT": ("MONTHS_BALANCE", "count"),
        "BB_MONTHS_MIN": ("MONTHS_BALANCE", "min"),
        "BB_MONTHS_MAX": ("MONTHS_BALANCE", "max"),
        "BB_DPD_MONTHS_COUNT": ("_st_dpd", "sum"),
    }
    for st in STATUS_VALUES:
        agg_spec[f"BB_STATUS_{st}_COUNT"] = (f"_st_{st}", "sum")

    grouped = work.groupby("SK_ID_BUREAU", as_index=False).agg(**agg_spec)
    return grouped


def finalize_bureau_level_balance(partials: list[pd.DataFrame]) -> pd.DataFrame:
    """Combine partial SK_ID_BUREAU summaries and compute proportions."""
    combined = pd.concat(partials, ignore_index=True)

    agg_dict: dict[str, str] = {
        "BB_MONTHS_COUNT": "sum",
        "BB_MONTHS_MIN": "min",
        "BB_MONTHS_MAX": "max",
        "BB_DPD_MONTHS_COUNT": "sum",
    }
    for st in STATUS_VALUES:
        agg_dict[f"BB_STATUS_{st}_COUNT"] = "sum"

    bureau_bb = combined.groupby("SK_ID_BUREAU", as_index=False).agg(agg_dict)

    for st in STATUS_VALUES:
        bureau_bb[f"BB_STATUS_{st}_RATIO"] = safe_divide(
            bureau_bb[f"BB_STATUS_{st}_COUNT"], bureau_bb["BB_MONTHS_COUNT"], fill_value=0.0
        ).astype(np.float32)

    bureau_bb["BB_DPD_RATIO"] = safe_divide(
        bureau_bb["BB_DPD_MONTHS_COUNT"], bureau_bb["BB_MONTHS_COUNT"], fill_value=0.0
    ).astype(np.float32)
    return bureau_bb


def aggregate_bureau_balance_to_applicant(
    bureau_bb: pd.DataFrame,
    bureau_map: pd.DataFrame,
) -> pd.DataFrame:
    """Merge SK_ID_BUREAU balance aggregates with bureau SK_ID_CURR map and aggregate by SK_ID_CURR."""
    merged = bureau_map[["SK_ID_CURR", "SK_ID_BUREAU"]].merge(
        bureau_bb, on="SK_ID_BUREAU", how="inner"
    )

    if merged.empty:
        return pd.DataFrame(columns=["SK_ID_CURR"])

    applicant_bb = merged.groupby("SK_ID_CURR", as_index=False).agg(
        BB_BUREAU_RECORDS_WITH_HISTORY=("SK_ID_BUREAU", "count"),
        BB_TOTAL_MONTHS_OBSERVED=("BB_MONTHS_COUNT", "sum"),
        BB_AVG_MONTHS_OBSERVED=("BB_MONTHS_COUNT", "mean"),
        BB_MONTHS_MIN=("BB_MONTHS_MIN", "min"),
        BB_MONTHS_MAX=("BB_MONTHS_MAX", "max"),
        BB_DPD_MONTHS_SUM=("BB_DPD_MONTHS_COUNT", "sum"),
        BB_DPD_RATIO_MEAN=("BB_DPD_RATIO", "mean"),
        BB_DPD_RATIO_MAX=("BB_DPD_RATIO", "max"),
        BB_STATUS_C_RATIO_MEAN=("BB_STATUS_C_RATIO", "mean"),
        BB_STATUS_0_RATIO_MEAN=("BB_STATUS_0_RATIO", "mean"),
        BB_STATUS_X_RATIO_MEAN=("BB_STATUS_X_RATIO", "mean"),
    )
    return optimize_dataframe_dtypes(applicant_bb, exclude_cols=["SK_ID_CURR"], inplace=True)


def process_bureau_balance(
    bureau_balance_path: Path,
    bureau_path: Path,
    chunksize: int = DEFAULT_CHUNKSIZE,
) -> pd.DataFrame:
    """Process bureau_balance.csv in chunks and aggregate to SK_ID_CURR via bureau.csv."""
    logger.info("Processing bureau_balance.csv in chunks (chunksize=%d)...", chunksize)
    partials: list[pd.DataFrame] = []
    for i, chunk in enumerate(
        read_csv_in_chunks(
            bureau_balance_path,
            chunksize=chunksize,
            usecols=["SK_ID_BUREAU", "MONTHS_BALANCE", "STATUS"],
        ),
        start=1,
    ):
        partials.append(aggregate_bureau_balance_chunk(chunk))
        if i % 20 == 0:
            logger.info("  bureau_balance processed %d chunks...", i)

    bureau_bb = finalize_bureau_level_balance(partials)
    logger.info("Aggregated bureau_balance to %d unique SK_ID_BUREAU records.", len(bureau_bb))

    bureau_map = pd.read_csv(bureau_path, usecols=["SK_ID_CURR", "SK_ID_BUREAU"], low_memory=False)
    applicant_bb = aggregate_bureau_balance_to_applicant(bureau_bb, bureau_map)
    logger.info("Aggregated bureau_balance to %d unique SK_ID_CURR records.", len(applicant_bb))
    return applicant_bb
