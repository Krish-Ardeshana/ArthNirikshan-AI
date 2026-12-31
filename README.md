# ArthNirikshan AI

> **Smarter Lending. Deeper Financial Insights.**

**ArthNirikshan AI** is an intelligent Credit Risk and Loan Default Prediction platform built on the Kaggle **Home Credit Default Risk** dataset. It analyzes historical loan applicant data, credit bureau records, and payment histories to estimate the probability of loan default.

---

## Project Objectives (Phase 1)

- Establish a clean, reproducible Machine Learning project foundation.
- Verify raw dataset integrity, schema, row/column counts, target presence, and missingness without altering original Kaggle CSV files.
- Perform a comprehensive, ML-safe Exploratory Data Analysis (EDA) across `application_train.csv`, `application_test.csv`, and all six auxiliary tables.
- Identify data quality issues, class imbalance, key financial predictors, and Phase 2 feature engineering opportunities.

---

## Technology Stack

- **Language:** Python 3.11
- **Data & Scientific Computing:** Pandas, NumPy, SciPy
- **Visualization:** Matplotlib, Seaborn
- **ML & Explainability (installed for Phase 2+):** Scikit-learn, XGBoost, LightGBM, SHAP, Joblib
- **Notebooks & Tooling:** Jupyter Notebook, IPyKernel, OpenPyXL

---

## Dataset Source

- **Dataset:** [Home Credit Default Risk (Kaggle)](https://www.kaggle.com/competitions/home-credit-default-risk)
- **Raw Data Location:** `data/raw/` (original CSVs are kept strictly read-only and excluded from Git).

---

## Project Folder Structure

```text
ArthNirikshan-AI/
├── data/
│   ├── raw/                     # Original Kaggle CSV files (read-only)
│   └── processed/               # Future Phase 2+ processed datasets
├── notebooks/
│   └── phase1_eda.ipynb         # Executable Phase 1 EDA notebook
├── src/
│   ├── config.py                # Centralized paths and constants
│   └── verify_dataset.py        # Dataset integrity & schema verification
├── reports/
│   ├── figures/                 # EDA visualizations (PNG)
│   ├── dataset_verification.json
│   ├── phase1_eda_summary.json
│   └── phase1_eda_report.md
├── models/                      # Future Phase 2+ trained model artifacts
├── docs/                        # Project documentation
├── scripts/                     # Utility scripts
├── requirements.txt
├── .gitignore
├── .env.example
└── README.md
```

---

## Environment Setup (Windows 11 / PowerShell)

1. **Create and activate the Python 3.11 virtual environment:**
   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```

---

## Dataset Setup

Place all extracted Kaggle Home Credit Default Risk CSV files inside `data/raw/`:
- `application_train.csv`
- `application_test.csv`
- `bureau.csv`
- `bureau_balance.csv`
- `previous_application.csv`
- `installments_payments.csv`
- `POS_CASH_balance.csv`
- `credit_card_balance.csv`
- `HomeCredit_columns_description.csv`
- `sample_submission.csv` (optional)

---

## How to Run Dataset Verification

```powershell
.venv\Scripts\python.exe src/verify_dataset.py
```

This generates `reports/dataset_verification.json` with file sizes, row/column counts, missing value summaries, duplicate ID checks, and `TARGET` column checks.

---

## How to Run the EDA Notebook

Execute the notebook from the command line:

```powershell
.venv\Scripts\python.exe -m jupyter nbconvert --to notebook --execute --inplace notebooks/phase1_eda.ipynb
```

Or launch Jupyter Notebook interactively:

```powershell
.venv\Scripts\python.exe -m jupyter notebook notebooks/phase1_eda.ipynb
```

---

## Phase 1 Deliverables

- `src/config.py` — Project paths and configuration constants.
- `src/verify_dataset.py` — Read-only dataset verification script.
- `reports/dataset_verification.json` — Automated dataset verification report.
- `notebooks/phase1_eda.ipynb` — Fully executed 10-section EDA notebook.
- `reports/figures/` — Publication-ready Matplotlib/Seaborn charts.
- `reports/phase1_eda_summary.json` & `reports/phase1_eda_report.md` — Structured EDA findings.

---

## Phase 2: Data Preprocessing & Feature Engineering

### Overview & Methodology

Phase 2 implements a modular, leakage-free, memory-efficient preprocessing pipeline in `src/preprocessing/` and `src/utils/`:

- **Application Processing (`src/preprocessing/application_processing.py`):**
  - Handles the `DAYS_EMPLOYED == 365243` sentinel via `EMPLOYMENT_DAYS_ANOMALY` and computes `EMPLOYMENT_YEARS`, `AGE_YEARS`, and `EMPLOYMENT_TO_AGE_RATIO`.
  - Computes zero-division-protected financial ratios (`CREDIT_TO_INCOME`, `ANNUITY_TO_INCOME`, `GOODS_PRICE_TO_CREDIT`, `CREDIT_TO_EMPLOYMENT`, `INCOME_PER_PERSON`, `CREDIT_PER_PERSON`, `ANNUITY_PER_PERSON`) and `EXT_SOURCE` summary statistics.
  - Preserves `TARGET` strictly in training data and aligns categorical dtypes consistently between train and test without fitting full-dataset encoders or imputers.
- **Auxiliary Table Aggregations:**
  - `bureau_balance_processing.py` & `bureau_processing.py`: Chunked `SK_ID_BUREAU` aggregation merged into `bureau.csv`, then aggregated to `SK_ID_CURR`.
  - `previous_application_processing.py`: Approval/refusal counts, rates, and credit amount statistics by `SK_ID_CURR`.
  - `installments_processing.py`: Chunked payment delay (`DAYS_ENTRY_PAYMENT - DAYS_INSTALMENT`), early/on-time/late counts, underpayment counts, and payment ratios.
  - `pos_cash_processing.py`: Chunked POS status counts, DPD metrics, and remaining/total installments.
  - `credit_card_processing.py`: Chunked balance, limit, zero-protected utilization (`AMT_BALANCE / AMT_CREDIT_LIMIT_ACTUAL`), drawings, payments, and DPD metrics.
- **Integration & Validation (`feature_engineering.py`, `data_validation.py`):**
  - Left-joins all applicant-level aggregates onto `application_train` and `application_test` by `SK_ID_CURR`.
  - Runs 12 automated validation checks (row counts, unique IDs, target separation, zero infinities, feature consistency, and unchanged raw CSVs).
- **Memory Optimization (`src/utils/memory_optimizer.py`):**
  - Uses chunked CSV reading (`chunksize=250,000`), safe numeric downcasting (`int8`/`int16`/`int32`/`float32`), `pyarrow` Parquet intermediates, explicit garbage collection, and resumable stage caching.

### Commands to Run (Phase 2)

```powershell
# Run full preprocessing pipeline (resumable from completed Parquet intermediates)
.venv\Scripts\python.exe src/run_preprocessing.py

# Force recomputation of all stages
.venv\Scripts\python.exe src/run_preprocessing.py --force

# Run unit tests
.venv\Scripts\python.exe -m pytest tests/ -v
```

### Phase 2 Outputs

- `data/processed/application_train_features.parquet`, `application_test_features.parquet`
- `data/processed/bureau_features.parquet`, `previous_application_features.parquet`, `installment_features.parquet`, `pos_cash_features.parquet`, `credit_card_features.parquet`
- `data/processed/train_final.parquet`, `data/processed/test_final.parquet`
- `reports/preprocessing_report.json`, `reports/feature_dictionary.csv`, `reports/feature_engineering_report.md`

### Known Limitations

- Missing values are intentionally preserved (not globally imputed) so Phase 3 cross-validation folds can fit imputers and encoders without data leakage.
- Constant/high-missingness columns (>50% missing) are documented rather than deleted in Phase 2.

