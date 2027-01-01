"""Application train and test preprocessing for ArthNirikshan AI."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config import DAYS_EMPLOYED_ANOMALY, ID_COL, TARGET_COL
from utils.memory_optimizer import optimize_dataframe_dtypes, safe_divide

logger = logging.getLogger("arthnirikshan.application")


def engineer_application_features(df: pd.DataFrame, is_train: bool = True) -> pd.DataFrame:
    """Apply deterministic, leakage-free feature engineering to application data."""
    out = df.copy()

    # Enforce target separation
    if is_train:
        if TARGET_COL not in out.columns:
            raise ValueError(f"Training data must contain '{TARGET_COL}' column.")
        out[TARGET_COL] = out[TARGET_COL].astype(np.int8)
    else:
        if TARGET_COL in out.columns:
            logger.warning("Removing unexpected '%s' column from test data.", TARGET_COL)
            out = out.drop(columns=[TARGET_COL])

    # Special handling: DAYS_EMPLOYED == 365243 sentinel
    if "DAYS_EMPLOYED" in out.columns:
        out["EMPLOYMENT_DAYS_ANOMALY"] = (out["DAYS_EMPLOYED"] == DAYS_EMPLOYED_ANOMALY).astype(np.int8)
        days_emp_clean = out["DAYS_EMPLOYED"].replace(DAYS_EMPLOYED_ANOMALY, np.nan)
        out["EMPLOYMENT_YEARS"] = (-days_emp_clean / 365.25).astype(np.float32)
    else:
        out["EMPLOYMENT_DAYS_ANOMALY"] = np.int8(0)
        out["EMPLOYMENT_YEARS"] = np.nan

    if "DAYS_BIRTH" in out.columns:
        out["AGE_YEARS"] = (-out["DAYS_BIRTH"] / 365.25).astype(np.float32)
    else:
        out["AGE_YEARS"] = np.nan

    out["EMPLOYMENT_TO_AGE_RATIO"] = safe_divide(out["EMPLOYMENT_YEARS"], out["AGE_YEARS"]).astype(np.float32)

    # Financial ratios (zero-division protected)
    amt_income = out["AMT_INCOME_TOTAL"] if "AMT_INCOME_TOTAL" in out.columns else np.nan
    amt_credit = out["AMT_CREDIT"] if "AMT_CREDIT" in out.columns else np.nan
    amt_annuity = out["AMT_ANNUITY"] if "AMT_ANNUITY" in out.columns else np.nan
    amt_goods = out["AMT_GOODS_PRICE"] if "AMT_GOODS_PRICE" in out.columns else np.nan
    cnt_fam = out["CNT_FAM_MEMBERS"] if "CNT_FAM_MEMBERS" in out.columns else np.nan

    out["CREDIT_TO_INCOME"] = safe_divide(amt_credit, amt_income).astype(np.float32)
    out["ANNUITY_TO_INCOME"] = safe_divide(amt_annuity, amt_income).astype(np.float32)
    out["GOODS_PRICE_TO_CREDIT"] = safe_divide(amt_goods, amt_credit).astype(np.float32)
    out["CREDIT_TO_EMPLOYMENT"] = safe_divide(amt_credit, out["EMPLOYMENT_YEARS"]).astype(np.float32)
    out["INCOME_PER_PERSON"] = safe_divide(amt_income, cnt_fam).astype(np.float32)
    out["CREDIT_PER_PERSON"] = safe_divide(amt_credit, cnt_fam).astype(np.float32)
    out["ANNUITY_PER_PERSON"] = safe_divide(amt_annuity, cnt_fam).astype(np.float32)

    # Row-wise external score summary (zero leakage)
    ext_cols = [c for c in ["EXT_SOURCE_1", "EXT_SOURCE_2", "EXT_SOURCE_3"] if c in out.columns]
    if ext_cols:
        ext_df = out[ext_cols]
        out["EXT_SOURCE_MEAN"] = ext_df.mean(axis=1).astype(np.float32)
        out["EXT_SOURCE_MIN"] = ext_df.min(axis=1).astype(np.float32)
        out["EXT_SOURCE_MAX"] = ext_df.max(axis=1).astype(np.float32)
        out["EXT_SOURCE_STD"] = ext_df.std(axis=1).astype(np.float32)
        out["EXT_SOURCE_MISSING_COUNT"] = ext_df.isna().sum(axis=1).astype(np.int8)

    return out


def align_categorical_columns(
    train_df: pd.DataFrame,
    test_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, list[str]]:
    """Ensure categorical/object columns have consistent string representation across train and test."""
    train_out = train_df.copy()
    test_out = test_df.copy()
    cat_cols = [
        c
        for c in train_out.columns
        if c not in {ID_COL, TARGET_COL}
        and (
            pd.api.types.is_object_dtype(train_out[c].dtype)
            or pd.api.types.is_string_dtype(train_out[c].dtype)
            or isinstance(train_out[c].dtype, pd.CategoricalDtype)
        )
    ]

    for col in cat_cols:
        train_out[col] = train_out[col].astype("string")
        if col in test_out.columns:
            test_out[col] = test_out[col].astype("string")

    return train_out, test_out, cat_cols


def inspect_application_quality(df: pd.DataFrame) -> dict[str, Any]:
    """Detect constant and high-missingness (>50%) columns for documentation without blind deletion."""
    feature_cols = [c for c in df.columns if c not in {ID_COL, TARGET_COL}]
    constant_cols = [c for c in feature_cols if df[c].nunique(dropna=False) <= 1]
    missing_pct = df[feature_cols].isna().mean() * 100.0
    high_missing_cols = {
        str(col): round(float(pct), 2)
        for col, pct in missing_pct[missing_pct > 50.0].sort_values(ascending=False).items()
    }
    return {
        "constant_columns": constant_cols,
        "high_missing_columns_gt_50pct": high_missing_cols,
        "total_columns_with_missing": int((missing_pct > 0).sum()),
    }


def process_application_data(
    train_path: Path,
    test_path: Path,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Load, preprocess, and optimize application_train and application_test."""
    logger.info("Loading application_train from %s", train_path)
    raw_train = pd.read_csv(train_path, low_memory=False)
    logger.info("Loading application_test from %s", test_path)
    raw_test = pd.read_csv(test_path, low_memory=False)

    train_proc = engineer_application_features(raw_train, is_train=True)
    test_proc = engineer_application_features(raw_test, is_train=False)

    train_proc, test_proc, cat_cols = align_categorical_columns(train_proc, test_proc)

    train_proc = optimize_dataframe_dtypes(train_proc, exclude_cols=[ID_COL, TARGET_COL], inplace=True)
    test_proc = optimize_dataframe_dtypes(test_proc, exclude_cols=[ID_COL], inplace=True)

    quality_info = inspect_application_quality(train_proc)
    quality_info["categorical_columns_count"] = len(cat_cols)
    quality_info["train_shape"] = [int(train_proc.shape[0]), int(train_proc.shape[1])]
    quality_info["test_shape"] = [int(test_proc.shape[0]), int(test_proc.shape[1])]

    logger.info(
        "Application processing complete: train=%s, test=%s, constant_cols=%d, high_missing_cols=%d",
        train_proc.shape,
        test_proc.shape,
        len(quality_info["constant_columns"]),
        len(quality_info["high_missing_columns_gt_50pct"]),
    )
    return train_proc, test_proc, quality_info
