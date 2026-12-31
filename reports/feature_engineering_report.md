# ArthNirikshan AI — Phase 2 Feature Engineering Report

- **Generated (UTC):** 2026-12-31T21:49:32.885759+00:00
- **Status:** PASSED
- **Total Duration:** 39.17s

## 1. Final Dataset Dimensions
- `train_final.parquet`: 307,511 rows x 222 columns
- `test_final.parquet`: 48,744 rows x 221 columns

## 2. Features by Source Dataset
- `application`: 137 columns
- `bureau`: 38 columns
- `previous_application`: 15 columns
- `credit_card_balance`: 13 columns
- `installments_payments`: 10 columns
- `POS_CASH_balance`: 8 columns
- `application_train`: 1 columns

## 3. Leakage-Safety & Validation Summary
- `TARGET` preserved strictly in training data and excluded from `test_final.parquet`.
- No scalers, imputers, or target encoders fitted on full data in Phase 2.
- All one-to-many auxiliary tables aggregated to `SK_ID_CURR` before left-joining.
- Zero-division protection applied to all financial ratios and `DAYS_EMPLOYED == 365243` sentinel handled via `EMPLOYMENT_DAYS_ANOMALY`.

## 4. Validation Checks
- `train_row_count_match`: PASSED
- `test_row_count_match`: PASSED
- `train_sk_id_curr_unique`: PASSED
- `test_sk_id_curr_unique`: PASSED
- `target_present_in_train`: PASSED
- `target_absent_in_test`: PASSED
- `target_valid_values_0_1`: PASSED
- `train_test_feature_consistency`: PASSED
- `no_duplicate_feature_names`: PASSED
- `no_infinite_values`: PASSED
- `all_processed_parquet_exist`: PASSED
- `raw_csv_files_unchanged`: PASSED