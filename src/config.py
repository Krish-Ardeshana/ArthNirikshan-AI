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
