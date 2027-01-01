"""Dataset verification script for ArthNirikshan AI (Phase 1).

Inspects all expected Home Credit Default Risk CSV files in data/raw/
without modifying them, and writes a structured verification report to
reports/dataset_verification.json.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from config import (
    EXPECTED_DATASET_FILES,
    ID_COL,
    OPTIONAL_DATASET_FILES,
    RAW_DATA_DIR,
    REPORTS_DIR,
    TARGET_COL,
    VERIFICATION_REPORT_PATH,
)


def _read_csv_chunks(file_path: Path, chunksize: int = 200_000):
    """Yield DataFrame chunks, falling back to latin1 if utf-8 fails."""
    try:
        reader = pd.read_csv(file_path, chunksize=chunksize, low_memory=False)
        for chunk in reader:
            yield chunk, "utf-8"
    except UnicodeDecodeError:
        reader = pd.read_csv(
            file_path, chunksize=chunksize, encoding="latin1", low_memory=False
        )
        for chunk in reader:
            yield chunk, "latin1"


def inspect_csv_file(file_path: Path) -> dict[str, Any]:
    """Inspect a single CSV file using chunked reading to stay memory-efficient."""
    size_bytes = file_path.stat().st_size
    size_mb = round(size_bytes / (1024 * 1024), 2)

    row_count = 0
    columns: list[str] = []
    missing_counts: pd.Series | None = None
    encoding_used = "utf-8"
    id_values: list[pd.Series] = []

    for chunk, enc in _read_csv_chunks(file_path):
        encoding_used = enc
        if not columns:
            columns = list(chunk.columns)
            missing_counts = pd.Series(0, index=columns, dtype="int64")
        row_count += len(chunk)
        missing_counts = missing_counts.add(chunk.isna().sum(), fill_value=0).astype("int64")
        if ID_COL in chunk.columns:
            id_values.append(chunk[ID_COL])

    total_cells = row_count * len(columns)
    total_missing = int(missing_counts.sum()) if missing_counts is not None else 0
    missing_pct_overall = round((total_missing / total_cells) * 100, 4) if total_cells > 0 else 0.0

    cols_with_missing = 0
    top_missing: list[dict[str, Any]] = []
    if missing_counts is not None and row_count > 0:
        non_zero = missing_counts[missing_counts > 0].sort_values(ascending=False)
        cols_with_missing = int(len(non_zero))
        for col, cnt in non_zero.head(10).items():
            top_missing.append(
                {
                    "column": str(col),
                    "missing_count": int(cnt),
                    "missing_pct": round((int(cnt) / row_count) * 100, 2),
                }
            )

    id_info: dict[str, Any] = {"has_sk_id_curr": ID_COL in columns}
    if id_values:
        all_ids = pd.concat(id_values, ignore_index=True)
        unique_ids = int(all_ids.nunique(dropna=True))
        duplicate_ids = int(len(all_ids) - unique_ids)
        id_info["unique_sk_id_curr"] = unique_ids
        id_info["duplicate_sk_id_curr_rows"] = duplicate_ids

    return {
        "filename": file_path.name,
        "exists": True,
        "size_bytes": size_bytes,
        "size_mb": size_mb,
        "encoding": encoding_used,
        "rows": row_count,
        "columns_count": len(columns),
        "columns": columns,
        "total_missing_cells": total_missing,
        "overall_missing_pct": missing_pct_overall,
        "columns_with_missing": cols_with_missing,
        "top_missing_columns": top_missing,
        **id_info,
    }


def verify_dataset() -> dict[str, Any]:
    """Run all dataset verification checks and save JSON report."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    all_files = EXPECTED_DATASET_FILES + OPTIONAL_DATASET_FILES
    files_report: dict[str, Any] = {}
    missing_required: list[str] = []

    print("=" * 72)
    print("ArthNirikshan AI - Dataset Verification")
    print(f"Raw data directory: {RAW_DATA_DIR}")
    print("=" * 72)

    for filename in all_files:
        file_path = RAW_DATA_DIR / filename
        is_optional = filename in OPTIONAL_DATASET_FILES
        if not file_path.exists():
            files_report[filename] = {"filename": filename, "exists": False, "optional": is_optional}
            if not is_optional:
                missing_required.append(filename)
            print(f"[MISSING] {filename} (optional={is_optional})")
            continue

        info = inspect_csv_file(file_path)
        info["optional"] = is_optional
        files_report[filename] = info
        print(
            f"[OK] {filename:<38} | {info['size_mb']:>7.2f} MB | "
            f"{info['rows']:>10,} rows x {info['columns_count']:>3} cols | "
            f"missing cols: {info['columns_with_missing']}"
        )

    # Specific integrity checks
    train_info = files_report.get("application_train.csv", {})
    test_info = files_report.get("application_test.csv", {})

    train_has_target = TARGET_COL in train_info.get("columns", [])
    test_missing_target = TARGET_COL not in test_info.get("columns", []) if test_info.get("exists") else False
    train_no_dup_ids = train_info.get("duplicate_sk_id_curr_rows", -1) == 0
    test_no_dup_ids = test_info.get("duplicate_sk_id_curr_rows", -1) == 0

    checks = {
        "all_required_files_present": len(missing_required) == 0,
        "missing_required_files": missing_required,
        "target_present_in_train": train_has_target,
        "target_absent_in_test": test_missing_target,
        "train_sk_id_curr_unique": train_no_dup_ids,
        "test_sk_id_curr_unique": test_no_dup_ids,
    }

    overall_passed = all(
        [
            checks["all_required_files_present"],
            checks["target_present_in_train"],
            checks["target_absent_in_test"],
            checks["train_sk_id_curr_unique"],
            checks["test_sk_id_curr_unique"],
        ]
    )

    report = {
        "project": "ArthNirikshan AI",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "raw_data_dir": str(RAW_DATA_DIR),
        "overall_status": "PASSED" if overall_passed else "FAILED",
        "integrity_checks": checks,
        "files": files_report,
    }

    with open(VERIFICATION_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print("-" * 72)
    print("Integrity Checks:")
    for key, val in checks.items():
        print(f"  - {key}: {val}")
    print(f"Overall Status: {report['overall_status']}")
    print(f"Report saved to: {VERIFICATION_REPORT_PATH}")
    print("=" * 72)

    return report


if __name__ == "__main__":
    verify_dataset()
