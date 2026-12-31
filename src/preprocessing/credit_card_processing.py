"""Credit card balance chunked processing for ArthNirikshan AI."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from config import DEFAULT_CHUNKSIZE
from utils.memory_optimizer import optimize_dataframe_dtypes, read_csv_in_chunks, safe_divide

logger = logging.getLogger("arthnirikshan.credit_card")


def aggregate_credit_card_chunk(df: pd.DataFrame) -> pd.DataFrame:
    """Compute associative partial aggregates for a credit_card_balance chunk."""
    work = df.copy()
    valid_limit = work["AMT_CREDIT_LIMIT_ACTUAL"].notna() & (work["AMT_CREDIT_LIMIT_ACTUAL"] > 0)
    util = pd.Series(np.nan, index=work.index, dtype="float64")
    util.loc[valid_limit] = safe_divide(
        work.loc[valid_limit, "AMT_BALANCE"],
        work.loc[valid_limit, "AMT_CREDIT_LIMIT_ACTUAL"],
    )

    work["_util"] = util
    work["_util_cnt"] = util.notna().astype(np.int32)
    work["_bal_cnt"] = work["AMT_BALANCE"].notna().astype(np.int32)
    work["_lim_cnt"] = work["AMT_CREDIT_LIMIT_ACTUAL"].notna().astype(np.int32)
    work["_minpay_cnt"] = work["AMT_INST_MIN_REGULARITY"].notna().astype(np.int32)
    work["_dpd_cnt"] = work["SK_DPD"].notna().astype(np.int32)
    work["_has_dpd_def"] = (work["SK_DPD_DEF"].fillna(0) > 0).astype(np.int32)

    return work.groupby("SK_ID_CURR", as_index=False).agg(
        CC_TOTAL_RECORDS=("SK_ID_PREV", "count"),
        _BAL_SUM=("AMT_BALANCE", "sum"),
        _BAL_CNT=("_bal_cnt", "sum"),
        CC_BALANCE_MAX=("AMT_BALANCE", "max"),
        _LIM_SUM=("AMT_CREDIT_LIMIT_ACTUAL", "sum"),
        _LIM_CNT=("_lim_cnt", "sum"),
        CC_CREDIT_LIMIT_MAX=("AMT_CREDIT_LIMIT_ACTUAL", "max"),
        _UTIL_SUM=("_util", "sum"),
        _UTIL_CNT=("_util_cnt", "sum"),
        CC_UTILIZATION_MAX=("_util", "max"),
        CC_DRAWINGS_TOTAL=("AMT_DRAWINGS_CURRENT", "sum"),
        CC_PAYMENT_TOTAL=("AMT_PAYMENT_TOTAL_CURRENT", "sum"),
        _MINPAY_SUM=("AMT_INST_MIN_REGULARITY", "sum"),
        _MINPAY_CNT=("_minpay_cnt", "sum"),
        _DPD_SUM=("SK_DPD", "sum"),
        _DPD_CNT=("_dpd_cnt", "sum"),
        CC_DPD_MAX=("SK_DPD", "max"),
        CC_DPD_DEF_COUNT=("_has_dpd_def", "sum"),
    )


def finalize_credit_card_aggregates(partials: list[pd.DataFrame]) -> pd.DataFrame:
    """Combine partial credit_card_balance chunks into final SK_ID_CURR features."""
    combined = pd.concat(partials, ignore_index=True)
    agg_df = combined.groupby("SK_ID_CURR", as_index=False).agg(
        CC_TOTAL_RECORDS=("CC_TOTAL_RECORDS", "sum"),
        _BAL_SUM=("_BAL_SUM", "sum"),
        _BAL_CNT=("_BAL_CNT", "sum"),
        CC_BALANCE_MAX=("CC_BALANCE_MAX", "max"),
        _LIM_SUM=("_LIM_SUM", "sum"),
        _LIM_CNT=("_LIM_CNT", "sum"),
        CC_CREDIT_LIMIT_MAX=("CC_CREDIT_LIMIT_MAX", "max"),
        _UTIL_SUM=("_UTIL_SUM", "sum"),
        _UTIL_CNT=("_UTIL_CNT", "sum"),
        CC_UTILIZATION_MAX=("CC_UTILIZATION_MAX", "max"),
        CC_DRAWINGS_TOTAL=("CC_DRAWINGS_TOTAL", "sum"),
        CC_PAYMENT_TOTAL=("CC_PAYMENT_TOTAL", "sum"),
        _MINPAY_SUM=("_MINPAY_SUM", "sum"),
        _MINPAY_CNT=("_MINPAY_CNT", "sum"),
        _DPD_SUM=("_DPD_SUM", "sum"),
        _DPD_CNT=("_DPD_CNT", "sum"),
        CC_DPD_MAX=("CC_DPD_MAX", "max"),
        CC_DPD_DEF_COUNT=("CC_DPD_DEF_COUNT", "sum"),
    )

    agg_df["CC_BALANCE_MEAN"] = safe_divide(agg_df["_BAL_SUM"], agg_df["_BAL_CNT"]).astype(np.float32)
    agg_df["CC_CREDIT_LIMIT_MEAN"] = safe_divide(agg_df["_LIM_SUM"], agg_df["_LIM_CNT"]).astype(np.float32)
    agg_df["CC_UTILIZATION_MEAN"] = safe_divide(agg_df["_UTIL_SUM"], agg_df["_UTIL_CNT"]).astype(np.float32)
    agg_df["CC_MIN_PAYMENT_MEAN"] = safe_divide(agg_df["_MINPAY_SUM"], agg_df["_MINPAY_CNT"]).astype(np.float32)
    agg_df["CC_DPD_MEAN"] = safe_divide(agg_df["_DPD_SUM"], agg_df["_DPD_CNT"]).astype(np.float32)

    agg_df = agg_df.drop(
        columns=[
            "_BAL_SUM",
            "_BAL_CNT",
            "_LIM_SUM",
            "_LIM_CNT",
            "_UTIL_SUM",
            "_UTIL_CNT",
            "_MINPAY_SUM",
            "_MINPAY_CNT",
            "_DPD_SUM",
            "_DPD_CNT",
        ]
    )
    return optimize_dataframe_dtypes(agg_df, exclude_cols=["SK_ID_CURR"], inplace=True)


def process_credit_card(
    cc_path: Path,
    chunksize: int = DEFAULT_CHUNKSIZE,
) -> pd.DataFrame:
    """Process credit_card_balance.csv in chunks and aggregate to SK_ID_CURR."""
    logger.info("Processing credit_card_balance.csv in chunks (chunksize=%d)...", chunksize)
    usecols = [
        "SK_ID_PREV",
        "SK_ID_CURR",
        "AMT_BALANCE",
        "AMT_CREDIT_LIMIT_ACTUAL",
        "AMT_DRAWINGS_CURRENT",
        "AMT_PAYMENT_TOTAL_CURRENT",
        "AMT_INST_MIN_REGULARITY",
        "SK_DPD",
        "SK_DPD_DEF",
    ]
    partials: list[pd.DataFrame] = []
    for i, chunk in enumerate(
        read_csv_in_chunks(cc_path, chunksize=chunksize, usecols=usecols),
        start=1,
    ):
        partials.append(aggregate_credit_card_chunk(chunk))
        if i % 10 == 0:
            logger.info("  credit_card_balance processed %d chunks...", i)

    agg_df = finalize_credit_card_aggregates(partials)
    logger.info("Credit card processing complete: %s", agg_df.shape)
    return agg_df
