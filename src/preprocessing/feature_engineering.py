"""Final feature integration and feature dictionary generation for ArthNirikshan AI."""

from __future__ import annotations

import logging
from typing import Iterable

import numpy as np
import pandas as pd

from config import ID_COL, TARGET_COL
from utils.memory_optimizer import optimize_dataframe_dtypes

logger = logging.getLogger("arthnirikshan.feature_engineering")

# Explicit metadata for engineered features in the feature dictionary
ENGINEERED_FEATURE_SPECS: dict[str, tuple[str, str, str, str]] = {
    "EMPLOYMENT_DAYS_ANOMALY": (
        "application",
        "Indicator for anomalous DAYS_EMPLOYED == 365243 sentinel",
        "1 if DAYS_EMPLOYED == 365243 else 0",
        "No missing values; binary indicator",
    ),
    "EMPLOYMENT_YEARS": (
        "application",
        "Cleaned employment duration in years",
        "-DAYS_EMPLOYED / 365.25 after replacing 365243 with NaN",
        "Sentinel 365243 preserved as NaN (not zero-filled)",
    ),
    "AGE_YEARS": (
        "application",
        "Applicant age in years",
        "-DAYS_BIRTH / 365.25",
        "Preserved as NaN if DAYS_BIRTH missing",
    ),
    "EMPLOYMENT_TO_AGE_RATIO": (
        "application",
        "Ratio of employment duration to applicant age",
        "safe_divide(EMPLOYMENT_YEARS, AGE_YEARS)",
        "NaN if denominator <= 0 or missing",
    ),
    "CREDIT_TO_INCOME": (
        "application",
        "Ratio of loan credit amount to total income",
        "safe_divide(AMT_CREDIT, AMT_INCOME_TOTAL)",
        "NaN if income is 0 or missing",
    ),
    "ANNUITY_TO_INCOME": (
        "application",
        "Ratio of loan annuity to total income",
        "safe_divide(AMT_ANNUITY, AMT_INCOME_TOTAL)",
        "NaN if income is 0 or missing",
    ),
    "GOODS_PRICE_TO_CREDIT": (
        "application",
        "Ratio of goods price to credit amount",
        "safe_divide(AMT_GOODS_PRICE, AMT_CREDIT)",
        "NaN if credit is 0 or missing",
    ),
    "CREDIT_TO_EMPLOYMENT": (
        "application",
        "Ratio of credit amount to employment years",
        "safe_divide(AMT_CREDIT, EMPLOYMENT_YEARS)",
        "NaN if employment years is 0 or missing",
    ),
    "INCOME_PER_PERSON": (
        "application",
        "Total income per family member",
        "safe_divide(AMT_INCOME_TOTAL, CNT_FAM_MEMBERS)",
        "NaN if family members is 0 or missing",
    ),
    "CREDIT_PER_PERSON": (
        "application",
        "Credit amount per family member",
        "safe_divide(AMT_CREDIT, CNT_FAM_MEMBERS)",
        "NaN if family members is 0 or missing",
    ),
    "ANNUITY_PER_PERSON": (
        "application",
        "Annuity amount per family member",
        "safe_divide(AMT_ANNUITY, CNT_FAM_MEMBERS)",
        "NaN if family members is 0 or missing",
    ),
    "EXT_SOURCE_MEAN": (
        "application",
        "Row-wise mean across EXT_SOURCE_1/2/3",
        "mean(EXT_SOURCE_1, EXT_SOURCE_2, EXT_SOURCE_3)",
        "Computed over available non-null scores",
    ),
    "EXT_SOURCE_MIN": (
        "application",
        "Row-wise minimum across EXT_SOURCE_1/2/3",
        "min(EXT_SOURCE_1, EXT_SOURCE_2, EXT_SOURCE_3)",
        "Computed over available non-null scores",
    ),
    "EXT_SOURCE_MAX": (
        "application",
        "Row-wise maximum across EXT_SOURCE_1/2/3",
        "max(EXT_SOURCE_1, EXT_SOURCE_2, EXT_SOURCE_3)",
        "Computed over available non-null scores",
    ),
    "EXT_SOURCE_STD": (
        "application",
        "Row-wise standard deviation across EXT_SOURCE_1/2/3",
        "std(EXT_SOURCE_1, EXT_SOURCE_2, EXT_SOURCE_3)",
        "NaN when <2 scores present",
    ),
    "EXT_SOURCE_MISSING_COUNT": (
        "application",
        "Count of missing external credit scores per applicant",
        "sum(isna(EXT_SOURCE_1..3))",
        "No missing values; count in [0, 3]",
    ),
}


def _validate_aux_table(aux_df: pd.DataFrame, name: str) -> None:
    if ID_COL not in aux_df.columns:
        raise ValueError(f"Auxiliary table '{name}' is missing join key '{ID_COL}'.")
    if aux_df[ID_COL].duplicated().any():
        raise ValueError(f"Auxiliary table '{name}' contains duplicate '{ID_COL}' rows.")


def integrate_features(
    train_app: pd.DataFrame,
    test_app: pd.DataFrame,
    aux_tables: dict[str, pd.DataFrame],
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, str]]:
    """Left-join all applicant-level auxiliary tables onto train and test application data."""
    if TARGET_COL not in train_app.columns:
        raise ValueError(f"Training application data must contain '{TARGET_COL}'.")
    if TARGET_COL in test_app.columns:
        raise ValueError(f"Test application data must NOT contain '{TARGET_COL}'.")

    train_final = train_app.copy()
    test_final = test_app.copy()

    source_map: dict[str, str] = {col: "application" for col in train_app.columns}

    for table_name, aux_df in aux_tables.items():
        if aux_df is None or aux_df.empty:
            logger.warning("Skipping empty auxiliary table '%s'.", table_name)
            continue
        _validate_aux_table(aux_df, table_name)

        overlap = set(train_final.columns).intersection(set(aux_df.columns)) - {ID_COL}
        if overlap:
            raise ValueError(
                f"Duplicate feature names detected when merging '{table_name}': {sorted(overlap)}"
            )

        for col in aux_df.columns:
            if col != ID_COL:
                source_map[col] = table_name

        train_final = train_final.merge(aux_df, on=ID_COL, how="left")
        test_final = test_final.merge(aux_df, on=ID_COL, how="left")
        logger.info("Merged '%s' (%d cols) -> train=%s, test=%s", table_name, aux_df.shape[1] - 1, train_final.shape, test_final.shape)

    # Enforce consistent feature column order between train and test (excluding TARGET)
    feature_cols = [c for c in train_final.columns if c != TARGET_COL]
    missing_in_test = set(feature_cols) - set(test_final.columns)
    extra_in_test = set(test_final.columns) - set(feature_cols)
    if missing_in_test or extra_in_test:
        raise ValueError(
            f"Train/test feature mismatch. Missing in test: {missing_in_test}, Extra in test: {extra_in_test}"
        )

    train_final = train_final[[TARGET_COL] + feature_cols]
    test_final = test_final[feature_cols]

    train_final = optimize_dataframe_dtypes(train_final, exclude_cols=[ID_COL, TARGET_COL], inplace=True)
    test_final = optimize_dataframe_dtypes(test_final, exclude_cols=[ID_COL], inplace=True)

    return train_final, test_final, source_map


def _infer_source_and_desc(col: str, source_map: dict[str, str]) -> tuple[str, str, str, str]:
    if col in ENGINEERED_FEATURE_SPECS:
        return ENGINEERED_FEATURE_SPECS[col]
    src = source_map.get(col, "application")
    if col == ID_COL:
        return ("application", "Unique loan applicant identifier", "Original SK_ID_CURR", "No missing values")
    if col == TARGET_COL:
        return ("application_train", "Binary loan default target (1 = payment difficulty)", "Original TARGET", "Training set only; excluded from test")
    if col.startswith("BUREAU_") or col.startswith("BB_"):
        return (src, f"Aggregated bureau/bureau_balance feature ({col})", "Grouped by SK_ID_CURR", "Left-joined; NaN if applicant has no bureau history")
    if col.startswith("PREV_"):
        return (src, f"Aggregated previous application feature ({col})", "Grouped by SK_ID_CURR", "Left-joined; NaN if no previous applications")
    if col.startswith("INSTALLMENT_"):
        return (src, f"Aggregated installment payment feature ({col})", "Grouped by SK_ID_CURR", "Left-joined; NaN if no installment history")
    if col.startswith("POS_"):
        return (src, f"Aggregated POS cash balance feature ({col})", "Grouped by SK_ID_CURR", "Left-joined; NaN if no POS history")
    if col.startswith("CC_"):
        return (src, f"Aggregated credit card balance feature ({col})", "Grouped by SK_ID_CURR", "Left-joined; NaN if no credit card history")
    return (src, f"Original Home Credit application feature ({col})", f"Raw column {col}", "Preserved as NaN for fold-safe Phase 3 imputation")


def build_feature_dictionary(
    train_final: pd.DataFrame,
    source_map: dict[str, str],
) -> pd.DataFrame:
    """Build feature dictionary DataFrame documenting all features in train_final."""
    rows = []
    for col in train_final.columns:
        src, desc, formula, missing_handling = _infer_source_and_desc(col, source_map)
        leakage_risk = "Target variable (must be excluded from features/test)" if col == TARGET_COL else "Low (leakage-free; no target or full-data fitting)"
        rows.append(
            {
                "feature_name": col,
                "data_type": str(train_final[col].dtype),
                "source_dataset": src,
                "description": desc,
                "calculation_formula": formula,
                "missing_value_handling": missing_handling,
                "potential_leakage_risk": leakage_risk,
            }
        )
    return pd.DataFrame(rows)
