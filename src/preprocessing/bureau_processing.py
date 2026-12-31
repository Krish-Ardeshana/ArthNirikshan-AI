"""Bureau credit history processing for ArthNirikshan AI."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from utils.memory_optimizer import optimize_dataframe_dtypes, safe_divide

logger = logging.getLogger("arthnirikshan.bureau")


def aggregate_bureau(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate bureau records to SK_ID_CURR level without duplicate feature names."""
    work = df.copy()

    credit_active = work["CREDIT_ACTIVE"].astype(str)
    work["_is_active"] = (credit_active == "Active").astype(np.int32)
    work["_is_closed"] = (credit_active == "Closed").astype(np.int32)
    work["_is_bad_debt"] = (credit_active == "Bad debt").astype(np.int32)
    work["_is_sold"] = (credit_active == "Sold").astype(np.int32)

    credit_type = work["CREDIT_TYPE"].astype(str)
    work["_type_consumer"] = (credit_type == "Consumer credit").astype(np.int32)
    work["_type_card"] = (credit_type == "Credit card").astype(np.int32)
    work["_type_mortgage"] = (credit_type == "Mortgage").astype(np.int32)

    agg_df = work.groupby("SK_ID_CURR", as_index=False).agg(
        BUREAU_TOTAL_RECORDS=("SK_ID_BUREAU", "count"),
        BUREAU_ACTIVE_COUNT=("_is_active", "sum"),
        BUREAU_CLOSED_COUNT=("_is_closed", "sum"),
        BUREAU_BAD_DEBT_COUNT=("_is_bad_debt", "sum"),
        BUREAU_SOLD_COUNT=("_is_sold", "sum"),
        BUREAU_TYPE_CONSUMER_COUNT=("_type_consumer", "sum"),
        BUREAU_TYPE_CARD_COUNT=("_type_card", "sum"),
        BUREAU_TYPE_MORTGAGE_COUNT=("_type_mortgage", "sum"),
        BUREAU_UNIQUE_CREDIT_TYPES=("CREDIT_TYPE", "nunique"),
        BUREAU_CREDIT_SUM=("AMT_CREDIT_SUM", "sum"),
        BUREAU_CREDIT_MEAN=("AMT_CREDIT_SUM", "mean"),
        BUREAU_CREDIT_MAX=("AMT_CREDIT_SUM", "max"),
        BUREAU_CREDIT_MIN=("AMT_CREDIT_SUM", "min"),
        BUREAU_DEBT_SUM=("AMT_CREDIT_SUM_DEBT", "sum"),
        BUREAU_DEBT_MEAN=("AMT_CREDIT_SUM_DEBT", "mean"),
        BUREAU_DEBT_MAX=("AMT_CREDIT_SUM_DEBT", "max"),
        BUREAU_OVERDUE_SUM=("AMT_CREDIT_SUM_OVERDUE", "sum"),
        BUREAU_OVERDUE_MAX=("AMT_CREDIT_SUM_OVERDUE", "max"),
        BUREAU_MAX_OVERDUE_MAX=("AMT_CREDIT_MAX_OVERDUE", "max"),
        BUREAU_PROLONGATION_SUM=("CNT_CREDIT_PROLONG", "sum"),
        BUREAU_DAYS_CREDIT_MIN=("DAYS_CREDIT", "min"),
        BUREAU_DAYS_CREDIT_MAX=("DAYS_CREDIT", "max"),
        BUREAU_DAYS_CREDIT_MEAN=("DAYS_CREDIT", "mean"),
        BUREAU_CREDIT_DAY_OVERDUE_MAX=("CREDIT_DAY_OVERDUE", "max"),
        BUREAU_CREDIT_DAY_OVERDUE_MEAN=("CREDIT_DAY_OVERDUE", "mean"),
    )

    agg_df["BUREAU_DEBT_TO_CREDIT_RATIO"] = safe_divide(
        agg_df["BUREAU_DEBT_SUM"], agg_df["BUREAU_CREDIT_SUM"]
    ).astype(np.float32)
    agg_df["BUREAU_ACTIVE_RATIO"] = safe_divide(
        agg_df["BUREAU_ACTIVE_COUNT"], agg_df["BUREAU_TOTAL_RECORDS"], fill_value=0.0
    ).astype(np.float32)

    return optimize_dataframe_dtypes(agg_df, exclude_cols=["SK_ID_CURR"], inplace=True)


def process_bureau(
    bureau_path: Path,
    bureau_balance_features: pd.DataFrame | None = None,
) -> pd.DataFrame:
    """Load bureau.csv, aggregate by SK_ID_CURR, and optionally merge bureau_balance applicant features."""
    logger.info("Loading bureau.csv from %s", bureau_path)
    bureau_df = pd.read_csv(bureau_path, low_memory=False)
    bureau_agg = aggregate_bureau(bureau_df)

    if bureau_balance_features is not None and not bureau_balance_features.empty:
        bureau_agg = bureau_agg.merge(bureau_balance_features, on="SK_ID_CURR", how="left")

    logger.info("Bureau processing complete: %s", bureau_agg.shape)
    return bureau_agg
