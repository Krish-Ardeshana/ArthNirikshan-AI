"""Main Phase 2 preprocessing & feature engineering runner for ArthNirikshan AI."""

from __future__ import annotations

import argparse
import gc
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# Ensure src/ is on sys.path when invoked as `python src/run_preprocessing.py`
SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from config import (
    DEFAULT_CHUNKSIZE,
    FEATURE_DICTIONARY_PATH,
    FEATURE_ENGINEERING_REPORT_PATH,
    PREPROCESSING_REPORT_PATH,
    PROCESSED_DATA_DIR,
    PROCESSED_FILES,
    RAW_DATA_DIR,
    REPORTS_DIR,
)
from preprocessing.application_processing import process_application_data
from preprocessing.bureau_balance_processing import process_bureau_balance
from preprocessing.bureau_processing import process_bureau
from preprocessing.credit_card_processing import process_credit_card
from preprocessing.data_validation import validate_final_datasets
from preprocessing.feature_engineering import build_feature_dictionary, integrate_features
from preprocessing.installments_processing import process_installments
from preprocessing.pos_cash_processing import process_pos_cash
from preprocessing.previous_application_processing import process_previous_applications
from utils.file_utils import ensure_dir, is_resumable_output_valid, load_parquet, save_parquet
from utils.logging_config import setup_logging
from utils.memory_optimizer import get_memory_usage_mb


def _write_markdown_report(report: dict[str, Any], feature_dict_df) -> None:
    """Write human-readable Phase 2 feature engineering report."""
    source_counts = feature_dict_df["source_dataset"].value_counts().to_dict()
    lines = [
        "# ArthNirikshan AI — Phase 2 Feature Engineering Report",
        "",
        f"- **Generated (UTC):** {report['generated_at_utc']}",
        f"- **Status:** {report['validation']['status']}",
        f"- **Total Duration:** {report['total_duration_seconds']:.2f}s",
        "",
        "## 1. Final Dataset Dimensions",
        f"- `train_final.parquet`: {report['validation']['summary']['train_shape'][0]:,} rows x {report['validation']['summary']['train_shape'][1]} columns",
        f"- `test_final.parquet`: {report['validation']['summary']['test_shape'][0]:,} rows x {report['validation']['summary']['test_shape'][1]} columns",
        "",
        "## 2. Features by Source Dataset",
    ]
    for src, cnt in source_counts.items():
        lines.append(f"- `{src}`: {cnt} columns")

    lines.extend([
        "",
        "## 3. Leakage-Safety & Validation Summary",
        "- `TARGET` preserved strictly in training data and excluded from `test_final.parquet`.",
        "- No scalers, imputers, or target encoders fitted on full data in Phase 2.",
        "- All one-to-many auxiliary tables aggregated to `SK_ID_CURR` before left-joining.",
        "- Zero-division protection applied to all financial ratios and `DAYS_EMPLOYED == 365243` sentinel handled via `EMPLOYMENT_DAYS_ANOMALY`.",
        "",
        "## 4. Validation Checks",
    ])
    for check_name, passed in report["validation"]["checks"].items():
        lines.append(f"- `{check_name}`: {'PASSED' if passed else 'FAILED'}")

    FEATURE_ENGINEERING_REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")


def run_pipeline(force: bool = False, chunksize: int = DEFAULT_CHUNKSIZE) -> dict[str, Any]:
    """Execute the full Phase 2 preprocessing and feature engineering pipeline."""
    start_time = time.perf_counter()
    ensure_dir(PROCESSED_DATA_DIR)
    ensure_dir(REPORTS_DIR)

    logger = setup_logging(log_file=REPORTS_DIR / "preprocessing.log")
    logger.info("=" * 72)
    logger.info("ArthNirikshan AI — Phase 2: Data Preprocessing & Feature Engineering")
    logger.info("Resume mode: %s | Chunksize: %d", "DISABLED (--force)" if force else "ENABLED", chunksize)
    logger.info("=" * 72)

    timings: dict[str, float] = {}
    app_quality: dict[str, Any] = {}

    # 1. Application train & test
    t0 = time.perf_counter()
    if (
        not force
        and is_resumable_output_valid(PROCESSED_FILES["application_train"], min_rows=307_511)
        and is_resumable_output_valid(PROCESSED_FILES["application_test"], min_rows=48_744)
    ):
        logger.info("[RESUME] Loading cached application_train & application_test Parquet...")
        train_app = load_parquet(PROCESSED_FILES["application_train"])
        test_app = load_parquet(PROCESSED_FILES["application_test"])
    else:
        train_app, test_app, app_quality = process_application_data(
            RAW_DATA_DIR / "application_train.csv",
            RAW_DATA_DIR / "application_test.csv",
        )
        save_parquet(train_app, PROCESSED_FILES["application_train"])
        save_parquet(test_app, PROCESSED_FILES["application_test"])
    timings["application"] = round(time.perf_counter() - t0, 2)

    # 2. Bureau + Bureau Balance
    t0 = time.perf_counter()
    if not force and is_resumable_output_valid(PROCESSED_FILES["bureau"]):
        logger.info("[RESUME] Loading cached bureau_features.parquet...")
        bureau_feat = load_parquet(PROCESSED_FILES["bureau"])
    else:
        bb_feat = process_bureau_balance(
            RAW_DATA_DIR / "bureau_balance.csv",
            RAW_DATA_DIR / "bureau.csv",
            chunksize=chunksize,
        )
        bureau_feat = process_bureau(RAW_DATA_DIR / "bureau.csv", bureau_balance_features=bb_feat)
        save_parquet(bureau_feat, PROCESSED_FILES["bureau"])
        del bb_feat
        gc.collect()
    timings["bureau_and_balance"] = round(time.perf_counter() - t0, 2)

    # 3. Previous applications
    t0 = time.perf_counter()
    if not force and is_resumable_output_valid(PROCESSED_FILES["previous_application"]):
        logger.info("[RESUME] Loading cached previous_application_features.parquet...")
        prev_feat = load_parquet(PROCESSED_FILES["previous_application"])
    else:
        prev_feat = process_previous_applications(RAW_DATA_DIR / "previous_application.csv")
        save_parquet(prev_feat, PROCESSED_FILES["previous_application"])
        gc.collect()
    timings["previous_application"] = round(time.perf_counter() - t0, 2)

    # 4. Installments payments
    t0 = time.perf_counter()
    if not force and is_resumable_output_valid(PROCESSED_FILES["installments"]):
        logger.info("[RESUME] Loading cached installment_features.parquet...")
        inst_feat = load_parquet(PROCESSED_FILES["installments"])
    else:
        inst_feat = process_installments(RAW_DATA_DIR / "installments_payments.csv", chunksize=chunksize)
        save_parquet(inst_feat, PROCESSED_FILES["installments"])
        gc.collect()
    timings["installments"] = round(time.perf_counter() - t0, 2)

    # 5. POS CASH balance
    t0 = time.perf_counter()
    if not force and is_resumable_output_valid(PROCESSED_FILES["pos_cash"]):
        logger.info("[RESUME] Loading cached pos_cash_features.parquet...")
        pos_feat = load_parquet(PROCESSED_FILES["pos_cash"])
    else:
        pos_feat = process_pos_cash(RAW_DATA_DIR / "POS_CASH_balance.csv", chunksize=chunksize)
        save_parquet(pos_feat, PROCESSED_FILES["pos_cash"])
        gc.collect()
    timings["pos_cash"] = round(time.perf_counter() - t0, 2)

    # 6. Credit card balance
    t0 = time.perf_counter()
    if not force and is_resumable_output_valid(PROCESSED_FILES["credit_card"]):
        logger.info("[RESUME] Loading cached credit_card_features.parquet...")
        cc_feat = load_parquet(PROCESSED_FILES["credit_card"])
    else:
        cc_feat = process_credit_card(RAW_DATA_DIR / "credit_card_balance.csv", chunksize=chunksize)
        save_parquet(cc_feat, PROCESSED_FILES["credit_card"])
        gc.collect()
    timings["credit_card"] = round(time.perf_counter() - t0, 2)

    # 7. Integrate final datasets
    t0 = time.perf_counter()
    aux_tables = {
        "bureau": bureau_feat,
        "previous_application": prev_feat,
        "installments_payments": inst_feat,
        "POS_CASH_balance": pos_feat,
        "credit_card_balance": cc_feat,
    }
    train_final, test_final, source_map = integrate_features(train_app, test_app, aux_tables)
    del train_app, test_app, bureau_feat, prev_feat, inst_feat, pos_feat, cc_feat
    gc.collect()

    save_parquet(train_final, PROCESSED_FILES["train_final"])
    save_parquet(test_final, PROCESSED_FILES["test_final"])
    timings["integration"] = round(time.perf_counter() - t0, 2)

    # 8. Feature dictionary & Validation
    feature_dict_df = build_feature_dictionary(train_final, source_map)
    feature_dict_df.to_csv(FEATURE_DICTIONARY_PATH, index=False)
    logger.info("Saved feature dictionary (%d entries) to %s", len(feature_dict_df), FEATURE_DICTIONARY_PATH)

    validation_result = validate_final_datasets(train_final, test_final)
    total_duration = round(time.perf_counter() - start_time, 2)

    report = {
        "project": "ArthNirikshan AI",
        "phase": "Phase 2: Data Preprocessing & Feature Engineering",
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "total_duration_seconds": total_duration,
        "stage_timings_seconds": timings,
        "memory_usage_mb": {
            "train_final": round(get_memory_usage_mb(train_final), 2),
            "test_final": round(get_memory_usage_mb(test_final), 2),
        },
        "feature_counts_by_source": {
            str(k): int(v) for k, v in feature_dict_df["source_dataset"].value_counts().to_dict().items()
        },
        "application_quality_notes": app_quality,
        "validation": validation_result,
    }

    with open(PREPROCESSING_REPORT_PATH, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    _write_markdown_report(report, feature_dict_df)

    logger.info("Phase 2 complete in %.2fs. Reports saved to %s", total_duration, REPORTS_DIR)
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Run ArthNirikshan AI Phase 2 preprocessing pipeline.")
    parser.add_argument("--force", action="store_true", help="Recompute all stages ignoring cached intermediate Parquet files.")
    parser.add_argument("--chunksize", type=int, default=DEFAULT_CHUNKSIZE, help="CSV chunk size for large auxiliary files.")
    args = parser.parse_args()
    run_pipeline(force=args.force, chunksize=args.chunksize)


if __name__ == "__main__":
    main()
