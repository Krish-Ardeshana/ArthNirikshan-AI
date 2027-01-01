"""POS CASH balance chunked processing for ArthNirikshan AI."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from config import DEFAULT_CHUNKSIZE
from utils.memory_optimizer import optimize_dataframe_dtypes, read_csv_in_chunks, safe_divide

logger = logging.getLogger("arthnirikshan.pos_cash")


def aggregate_pos_cash_chunk(df: pd.DataFrame) -> pd.DataFrame:
    """Compute associative partial aggregates for a POS_CASH_balance chunk."""
    work = df.copy()
    status = work["NAME_CONTRACT_STATUS"].astype(str)
    work["_is_active"] = (status == "Active").astype(np.int32)
    work["_is_completed"] = (status == "Completed").astype(np.int32)
    work["_has_dpd_def"] = (work["SK_DPD_DEF"].fillna(0) > 0).astype(np.int32)
    work["_dpd_valid"] = work["SK_DPD"].notna().astype(np.int32)
    work["_inst_rem_valid"] = work["CNT_INSTALMENT_FUTURE"].notna().astype(np.int32)
    work["_inst_tot_valid"] = work["CNT_INSTALMENT"].notna().astype(np.int32)

    return work.groupby("SK_ID_CURR", as_index=False).agg(
        POS_TOTAL_RECORDS=("SK_ID_PREV", "count"),
        POS_ACTIVE_COUNT=("_is_active", "sum"),
        POS_COMPLETED_COUNT=("_is_completed", "sum"),
        _DPD_SUM=("SK_DPD", "sum"),
        _DPD_CNT=("_dpd_valid", "sum"),
        POS_DPD_MAX=("SK_DPD", "max"),
        POS_DPD_DEF_COUNT=("_has_dpd_def", "sum"),
        _INST_REM_SUM=("CNT_INSTALMENT_FUTURE", "sum"),
        _INST_REM_CNT=("_inst_rem_valid", "sum"),
        _INST_TOT_SUM=("CNT_INSTALMENT", "sum"),
        _INST_TOT_CNT=("_inst_tot_valid", "sum"),
    )


def finalize_pos_cash_aggregates(partials: list[pd.DataFrame]) -> pd.DataFrame:
    """Combine partial POS_CASH_balance chunks into final SK_ID_CURR features."""
    combined = pd.concat(partials, ignore_index=True)
    agg_df = combined.groupby("SK_ID_CURR", as_index=False).agg(
        POS_TOTAL_RECORDS=("POS_TOTAL_RECORDS", "sum"),
        POS_ACTIVE_COUNT=("POS_ACTIVE_COUNT", "sum"),
        POS_COMPLETED_COUNT=("POS_COMPLETED_COUNT", "sum"),
        _DPD_SUM=("_DPD_SUM", "sum"),
        _DPD_CNT=("_DPD_CNT", "sum"),
        POS_DPD_MAX=("POS_DPD_MAX", "max"),
        POS_DPD_DEF_COUNT=("POS_DPD_DEF_COUNT", "sum"),
        _INST_REM_SUM=("_INST_REM_SUM", "sum"),
        _INST_REM_CNT=("_INST_REM_CNT", "sum"),
        _INST_TOT_SUM=("_INST_TOT_SUM", "sum"),
        _INST_TOT_CNT=("_INST_TOT_CNT", "sum"),
    )

    agg_df["POS_DPD_MEAN"] = safe_divide(agg_df["_DPD_SUM"], agg_df["_DPD_CNT"]).astype(np.float32)
    agg_df["POS_INSTALLMENTS_REMAINING_MEAN"] = safe_divide(
        agg_df["_INST_REM_SUM"], agg_df["_INST_REM_CNT"]
    ).astype(np.float32)
    agg_df["POS_INSTALLMENTS_TOTAL_MEAN"] = safe_divide(
        agg_df["_INST_TOT_SUM"], agg_df["_INST_TOT_CNT"]
    ).astype(np.float32)

    agg_df = agg_df.drop(
        columns=[
            "_DPD_SUM",
            "_DPD_CNT",
            "_INST_REM_SUM",
            "_INST_REM_CNT",
            "_INST_TOT_SUM",
            "_INST_TOT_CNT",
        ]
    )
    return optimize_dataframe_dtypes(agg_df, exclude_cols=["SK_ID_CURR"], inplace=True)


def process_pos_cash(
    pos_path: Path,
    chunksize: int = DEFAULT_CHUNKSIZE,
) -> pd.DataFrame:
    """Process POS_CASH_balance.csv in chunks and aggregate to SK_ID_CURR."""
    logger.info("Processing POS_CASH_balance.csv in chunks (chunksize=%d)...", chunksize)
    usecols = [
        "SK_ID_PREV",
        "SK_ID_CURR",
        "CNT_INSTALMENT",
        "CNT_INSTALMENT_FUTURE",
        "NAME_CONTRACT_STATUS",
        "SK_DPD",
        "SK_DPD_DEF",
    ]
    partials: list[pd.DataFrame] = []
    for i, chunk in enumerate(
        read_csv_in_chunks(pos_path, chunksize=chunksize, usecols=usecols),
        start=1,
    ):
        partials.append(aggregate_pos_cash_chunk(chunk))
        if i % 15 == 0:
            logger.info("  POS_CASH_balance processed %d chunks...", i)

    agg_df = finalize_pos_cash_aggregates(partials)
    logger.info("POS_CASH processing complete: %s", agg_df.shape)
    return agg_df
