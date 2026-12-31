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
