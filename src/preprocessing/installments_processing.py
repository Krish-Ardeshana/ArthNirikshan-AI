"""Installment payments chunked processing for ArthNirikshan AI."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from config import DEFAULT_CHUNKSIZE
from utils.memory_optimizer import optimize_dataframe_dtypes, read_csv_in_chunks, safe_divide

logger = logging.getLogger("arthnirikshan.installments")


def aggregate_installments_chunk(df: pd.DataFrame) -> pd.DataFrame:
    """Compute associative partial aggregates for an installments_payments chunk."""
    work = df.copy()
    delay = work["DAYS_ENTRY_PAYMENT"] - work["DAYS_INSTALMENT"]
    valid_delay = delay.notna()

    work["_delay"] = delay
    work["_valid_delay"] = valid_delay.astype(np.int32)
    work["_is_late"] = (valid_delay & (delay > 0)).astype(np.int32)
    work["_is_on_time"] = (valid_delay & (delay == 0)).astype(np.int32)
    work["_is_early"] = (valid_delay & (delay < 0)).astype(np.int32)

    valid_amt = work["AMT_PAYMENT"].notna() & work["AMT_INSTALMENT"].notna()
    work["_is_underpayment"] = (valid_amt & (work["AMT_PAYMENT"] < work["AMT_INSTALMENT"])).astype(np.int32)

    return work.groupby("SK_ID_CURR", as_index=False).agg(
        INSTALLMENT_TOTAL_RECORDS=("SK_ID_PREV", "count"),
        INSTALLMENT_LATE_COUNT=("_is_late", "sum"),
        INSTALLMENT_ON_TIME_COUNT=("_is_on_time", "sum"),
        INSTALLMENT_EARLY_COUNT=("_is_early", "sum"),
        _DELAY_SUM=("_delay", "sum"),
        _DELAY_COUNT=("_valid_delay", "sum"),
        INSTALLMENT_MAX_DELAY=("_delay", "max"),
        INSTALLMENT_UNDERPAYMENT_COUNT=("_is_underpayment", "sum"),
        INSTALLMENT_PAYMENT_TOTAL=("AMT_PAYMENT", "sum"),
        INSTALLMENT_INSTALMENT_TOTAL=("AMT_INSTALMENT", "sum"),
    )


def finalize_installments_aggregates(partials: list[pd.DataFrame]) -> pd.DataFrame:
    """Combine partial chunk aggregates into final SK_ID_CURR installment features."""
    combined = pd.concat(partials, ignore_index=True)
    agg_df = combined.groupby("SK_ID_CURR", as_index=False).agg(
        INSTALLMENT_TOTAL_RECORDS=("INSTALLMENT_TOTAL_RECORDS", "sum"),
        INSTALLMENT_LATE_COUNT=("INSTALLMENT_LATE_COUNT", "sum"),
        INSTALLMENT_ON_TIME_COUNT=("INSTALLMENT_ON_TIME_COUNT", "sum"),
        INSTALLMENT_EARLY_COUNT=("INSTALLMENT_EARLY_COUNT", "sum"),
        _DELAY_SUM=("_DELAY_SUM", "sum"),
        _DELAY_COUNT=("_DELAY_COUNT", "sum"),
        INSTALLMENT_MAX_DELAY=("INSTALLMENT_MAX_DELAY", "max"),
        INSTALLMENT_UNDERPAYMENT_COUNT=("INSTALLMENT_UNDERPAYMENT_COUNT", "sum"),
        INSTALLMENT_PAYMENT_TOTAL=("INSTALLMENT_PAYMENT_TOTAL", "sum"),
        INSTALLMENT_INSTALMENT_TOTAL=("INSTALLMENT_INSTALMENT_TOTAL", "sum"),
    )

    agg_df["INSTALLMENT_AVG_DELAY"] = safe_divide(
        agg_df["_DELAY_SUM"], agg_df["_DELAY_COUNT"]
    ).astype(np.float32)
    agg_df["INSTALLMENT_PAYMENT_RATIO"] = safe_divide(
        agg_df["INSTALLMENT_PAYMENT_TOTAL"], agg_df["INSTALLMENT_INSTALMENT_TOTAL"]
    ).astype(np.float32)

    agg_df = agg_df.drop(columns=["_DELAY_SUM", "_DELAY_COUNT"])
    return optimize_dataframe_dtypes(agg_df, exclude_cols=["SK_ID_CURR"], inplace=True)


def process_installments(
    installments_path: Path,
    chunksize: int = DEFAULT_CHUNKSIZE,
) -> pd.DataFrame:
    """Process installments_payments.csv in chunks and aggregate to SK_ID_CURR."""
    logger.info("Processing installments_payments.csv in chunks (chunksize=%d)...", chunksize)
    usecols = [
        "SK_ID_PREV",
        "SK_ID_CURR",
        "DAYS_INSTALMENT",
        "DAYS_ENTRY_PAYMENT",
        "AMT_INSTALMENT",
        "AMT_PAYMENT",
    ]
    partials: list[pd.DataFrame] = []
    for i, chunk in enumerate(
        read_csv_in_chunks(installments_path, chunksize=chunksize, usecols=usecols),
        start=1,
    ):
        partials.append(aggregate_installments_chunk(chunk))
        if i % 15 == 0:
            logger.info("  installments_payments processed %d chunks...", i)

    agg_df = finalize_installments_aggregates(partials)
    logger.info("Installments processing complete: %s", agg_df.shape)
    return agg_df
