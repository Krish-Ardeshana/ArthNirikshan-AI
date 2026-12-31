"""Data validation checks for ArthNirikshan AI Phase 2 outputs."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from config import ID_COL, PROCESSED_FILES, RAW_DATA_DIR, TARGET_COL, VERIFICATION_REPORT_PATH

logger = logging.getLogger("arthnirikshan.validation")


def _count_infinite_values(df: pd.DataFrame) -> dict[str, int]:
    """Return mapping of numeric columns containing +/-inf to their infinite counts."""
    inf_cols: dict[str, int] = {}
    num_df = df.select_dtypes(include=[np.number])
    for col in num_df.columns:
        arr = num_df[col].to_numpy()
        cnt = int(np.isinf(arr).sum())
        if cnt > 0:
            inf_cols[col] = cnt
    return inf_cols


def validate_raw_files_unchanged() -> tuple[bool, list[str]]:
    """Verify original raw CSV file sizes match Phase 1 verification report if present."""
    if not VERIFICATION_REPORT_PATH.exists():
        return True, ["Phase 1 dataset_verification.json not found; skipped byte-size comparison."]

    with open(VERIFICATION_REPORT_PATH, encoding="utf-8") as f:
        phase1 = json.load(f)

    mismatches: list[str] = []
    for fname, info in phase1.get("files", {}).items():
        if not info.get("exists"):
            continue
        raw_path = RAW_DATA_DIR / fname
        if not raw_path.exists():
            mismatches.append(f"Missing raw file: {fname}")
        elif raw_path.stat().st_size != info.get("size_bytes"):
            mismatches.append(f"Modified size for {fname}: expected {info.get('size_bytes')}, got {raw_path.stat().st_size}")

    return len(mismatches) == 0, mismatches


def validate_final_datasets(
    train_final: pd.DataFrame,
    test_final: pd.DataFrame,
    expected_train_rows: int = 307_511,
    expected_test_rows: int = 48_744,
    check_intermediate_files: bool = True,
    check_raw_files: bool = True,
) -> dict[str, Any]:
    """Run all 12 Phase 2 data validation checks and raise ValueError on critical failures."""
    errors: list[str] = []

    # 1 & 2. Row counts
    train_rows_ok = len(train_final) == expected_train_rows
    if not train_rows_ok:
        errors.append(f"Expected {expected_train_rows} train rows, got {len(train_final)}.")

    test_rows_ok = len(test_final) == expected_test_rows
    if not test_rows_ok:
        errors.append(f"Expected {expected_test_rows} test rows, got {len(test_final)}.")

    # 3. Unique SK_ID_CURR
    train_id_unique = ID_COL in train_final.columns and not train_final[ID_COL].duplicated().any()
    test_id_unique = ID_COL in test_final.columns and not test_final[ID_COL].duplicated().any()
    if not train_id_unique:
        errors.append(f"Duplicate or missing '{ID_COL}' in train_final.")
    if not test_id_unique:
        errors.append(f"Duplicate or missing '{ID_COL}' in test_final.")

    # 4. TARGET exists only in training
    target_in_train = TARGET_COL in train_final.columns
    target_absent_in_test = TARGET_COL not in test_final.columns
    if not target_in_train:
        errors.append(f"'{TARGET_COL}' missing from train_final.")
    if not target_absent_in_test:
        errors.append(f"'{TARGET_COL}' leaked into test_final.")

    # 5. TARGET values valid (0 and 1 only)
    target_valid_values = False
    if target_in_train:
        unique_targets = set(train_final[TARGET_COL].dropna().unique().tolist())
        target_valid_values = unique_targets.issubset({0, 1}) and len(unique_targets) > 0
        if not target_valid_values:
            errors.append(f"Invalid '{TARGET_COL}' values found: {unique_targets}")

    # 6 & 7. Feature consistency between train and test (excluding TARGET)
    train_features = [c for c in train_final.columns if c != TARGET_COL]
    test_features = list(test_final.columns)
    features_consistent = train_features == test_features
    if not features_consistent:
        diff_train = set(train_features) - set(test_features)
        diff_test = set(test_features) - set(train_features)
        errors.append(f"Train/test feature mismatch. Train-only={diff_train}, Test-only={diff_test}")

    # 8. No duplicated feature names
    no_dup_cols = (not train_final.columns.duplicated().any()) and (not test_final.columns.duplicated().any())
    if not no_dup_cols:
        errors.append("Duplicate column names detected in final datasets.")

    # 9. No infinite values
    train_inf = _count_infinite_values(train_final)
    test_inf = _count_infinite_values(test_final)
    no_inf_values = (len(train_inf) == 0) and (len(test_inf) == 0)
    if not no_inf_values:
        errors.append(f"Infinite values detected. Train: {train_inf}, Test: {test_inf}")

    # 10. Document missing values
    train_missing_cols = int((train_final.isna().sum() > 0).sum())
    test_missing_cols = int((test_final.isna().sum() > 0).sum())

    # 11. Intermediate & final files exist
    missing_outputs: list[str] = []
    if check_intermediate_files:
        for key, path in PROCESSED_FILES.items():
            if not path.exists() or path.stat().st_size == 0:
                missing_outputs.append(str(path))
        if missing_outputs:
            errors.append(f"Missing processed Parquet outputs: {missing_outputs}")

    # 12. Raw CSV files unchanged
    raw_unchanged = True
    raw_notes: list[str] = []
    if check_raw_files:
        raw_unchanged, raw_notes = validate_raw_files_unchanged()
        if not raw_unchanged:
            errors.extend(raw_notes)

    validation_report = {
        "status": "PASSED" if len(errors) == 0 else "FAILED",
        "checks": {
            "train_row_count_match": train_rows_ok,
            "test_row_count_match": test_rows_ok,
            "train_sk_id_curr_unique": train_id_unique,
            "test_sk_id_curr_unique": test_id_unique,
            "target_present_in_train": target_in_train,
            "target_absent_in_test": target_absent_in_test,
            "target_valid_values_0_1": target_valid_values,
            "train_test_feature_consistency": features_consistent,
            "no_duplicate_feature_names": no_dup_cols,
            "no_infinite_values": no_inf_values,
            "all_processed_parquet_exist": len(missing_outputs) == 0,
            "raw_csv_files_unchanged": raw_unchanged,
        },
        "summary": {
            "train_shape": [int(train_final.shape[0]), int(train_final.shape[1])],
            "test_shape": [int(test_final.shape[0]), int(test_final.shape[1])],
            "train_columns_with_missing": train_missing_cols,
            "test_columns_with_missing": test_missing_cols,
        },
        "errors": errors,
        "notes": raw_notes,
    }

    if errors:
        raise ValueError("Data validation failed:\n- " + "\n- ".join(errors))

    logger.info("All 12 data validation checks PASSED.")
    return validation_report
