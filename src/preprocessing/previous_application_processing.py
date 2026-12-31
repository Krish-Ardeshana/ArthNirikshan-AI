"""Previous application history processing for ArthNirikshan AI."""

from __future__ import annotations

import logging
from pathlib import Path

import numpy as np
import pandas as pd

from utils.memory_optimizer import optimize_dataframe_dtypes, safe_divide

logger = logging.getLogger("arthnirikshan.previous_application")


def aggregate_previous_applications(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate previous_application records to SK_ID_CURR level."""
    work = df.copy()
    status = work["NAME_CONTRACT_STATUS"].astype(str)

    work["_is_approved"] = (status == "Approved").astype(np.int32)
    work["_is_refused"] = (status == "Refused").astype(np.int32)
    work["_is_canceled"] = (status == "Canceled").astype(np.int32)
    work["_is_unused"] = (status == "Unused offer").astype(np.int32)

    agg_df = work.groupby("SK_ID_CURR", as_index=False).agg(
        PREV_TOTAL_APPLICATIONS=("SK_ID_PREV", "count"),
        PREV_APPROVED_COUNT=("_is_approved", "sum"),
        PREV_REFUSED_COUNT=("_is_refused", "sum"),
        PREV_CANCELED_COUNT=("_is_canceled", "sum"),
        PREV_UNUSED_COUNT=("_is_unused", "sum"),
        PREV_CREDIT_MEAN=("AMT_CREDIT", "mean"),
        PREV_CREDIT_MAX=("AMT_CREDIT", "max"),
        PREV_CREDIT_MIN=("AMT_CREDIT", "min"),
        PREV_APPLICATION_AMOUNT_MEAN=("AMT_APPLICATION", "mean"),
        PREV_DOWN_PAYMENT_MEAN=("AMT_DOWN_PAYMENT", "mean"),
        PREV_ANNUITY_MEAN=("AMT_ANNUITY", "mean"),
        PREV_DAYS_DECISION_MEAN=("DAYS_DECISION", "mean"),
        PREV_CNT_PAYMENT_MEAN=("CNT_PAYMENT", "mean"),
    )

    agg_df["PREV_APPROVAL_RATE"] = safe_divide(
        agg_df["PREV_APPROVED_COUNT"], agg_df["PREV_TOTAL_APPLICATIONS"], fill_value=0.0
    ).astype(np.float32)
    agg_df["PREV_REFUSAL_RATE"] = safe_divide(
        agg_df["PREV_REFUSED_COUNT"], agg_df["PREV_TOTAL_APPLICATIONS"], fill_value=0.0
    ).astype(np.float32)

    return optimize_dataframe_dtypes(agg_df, exclude_cols=["SK_ID_CURR"], inplace=True)


def process_previous_applications(prev_path: Path) -> pd.DataFrame:
    """Load and aggregate previous_application.csv by SK_ID_CURR."""
    logger.info("Loading previous_application.csv from %s", prev_path)
    usecols = [
        "SK_ID_PREV",
        "SK_ID_CURR",
        "NAME_CONTRACT_STATUS",
        "AMT_CREDIT",
        "AMT_APPLICATION",
        "AMT_DOWN_PAYMENT",
        "AMT_ANNUITY",
        "DAYS_DECISION",
        "CNT_PAYMENT",
    ]
    prev_df = pd.read_csv(prev_path, usecols=usecols, low_memory=False)
    agg_df = aggregate_previous_applications(prev_df)
    logger.info("Previous application processing complete: %s", agg_df.shape)
    return agg_df
