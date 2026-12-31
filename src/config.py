"""Project configuration and path definitions for ArthNirikshan AI."""

from pathlib import Path

PROJECT_NAME = "ArthNirikshan AI"
PROJECT_TAGLINE = "Smarter Lending. Deeper Financial Insights."

# Core directories
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
NOTEBOOKS_DIR = PROJECT_ROOT / "notebooks"
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
MODELS_DIR = PROJECT_ROOT / "models"
DOCS_DIR = PROJECT_ROOT / "docs"
SCRIPTS_DIR = PROJECT_ROOT / "scripts"

# Dataset constants
TARGET_COL = "TARGET"
ID_COL = "SK_ID_CURR"
RANDOM_STATE = 42

EXPECTED_DATASET_FILES = [
    "application_train.csv",
    "application_test.csv",
    "bureau.csv",
    "bureau_balance.csv",
    "previous_application.csv",
    "installments_payments.csv",
    "POS_CASH_balance.csv",
    "credit_card_balance.csv",
    "HomeCredit_columns_description.csv",
]

OPTIONAL_DATASET_FILES = [
    "sample_submission.csv",
]

VERIFICATION_REPORT_PATH = REPORTS_DIR / "dataset_verification.json"
EDA_SUMMARY_PATH = REPORTS_DIR / "phase1_eda_summary.json"
EDA_REPORT_PATH = REPORTS_DIR / "phase1_eda_report.md"

# Phase 2 constants & output paths
DEFAULT_CHUNKSIZE = 250_000
DAYS_EMPLOYED_ANOMALY = 365243

PREPROCESSING_REPORT_PATH = REPORTS_DIR / "preprocessing_report.json"
FEATURE_DICTIONARY_PATH = REPORTS_DIR / "feature_dictionary.csv"
FEATURE_ENGINEERING_REPORT_PATH = REPORTS_DIR / "feature_engineering_report.md"

PROCESSED_FILES = {
    "application_train": PROCESSED_DATA_DIR / "application_train_features.parquet",
    "application_test": PROCESSED_DATA_DIR / "application_test_features.parquet",
    "bureau": PROCESSED_DATA_DIR / "bureau_features.parquet",
    "previous_application": PROCESSED_DATA_DIR / "previous_application_features.parquet",
    "installments": PROCESSED_DATA_DIR / "installment_features.parquet",
    "pos_cash": PROCESSED_DATA_DIR / "pos_cash_features.parquet",
    "credit_card": PROCESSED_DATA_DIR / "credit_card_features.parquet",
    "train_final": PROCESSED_DATA_DIR / "train_final.parquet",
    "test_final": PROCESSED_DATA_DIR / "test_final.parquet",
}
