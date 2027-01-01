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


---

## Phase 3: Machine Learning Model Development & Evaluation

### Architecture & Methodology

Phase 3 implements a modular, leakage-safe ML training, tuning, calibration, and explainability pipeline in `src/modeling/`:

- **Data Loading & Stratified Splitting (`data_loader.py`, `data_splitter.py`):** Loads `train_final.parquet` and `test_final.parquet`, removes `SK_ID_CURR` and `TARGET` from features, and creates an 80/20 stratified train/validation split (`random_state=42`).
- **Leakage-Safe Preprocessing (`preprocessing_pipeline.py`):** Uses scikit-learn `ColumnTransformer` + `Pipeline` (median imputation + optional `StandardScaler` for Logistic Regression; constant `'MISSING'` + `OneHotEncoder(handle_unknown='ignore')` for categoricals), fitted strictly on training folds.
- **Candidate Models & Class Imbalance (`model_factory.py`, `train_models.py`):**
  - `logistic_regression` (`class_weight='balanced'` vs unweighted baseline)
  - `random_forest` (`class_weight='balanced_subsample'`)
  - `xgboost` (`eval_metric='aucpr'`, training-split `scale_pos_weight`)
  - `lightgbm` (`objective='binary'`, training-split `scale_pos_weight`)
- **Hyperparameter Tuning (`hyperparameter_tuning.py`):** Resumable Optuna 3-fold `StratifiedKFold` optimizing **PR-AUC (Average Precision)** on the 80% training split only.
- **Evaluation, Thresholds & Calibration (`evaluate_models.py`, `threshold_optimizer.py`, `calibration.py`, `model_comparison.py`):** Evaluates 10 metrics at threshold `0.50`, optimizes thresholds (`0.05..0.95`) including a cost-sensitive objective, compares Original vs Sigmoid vs Isotonic calibration (fitted via 3-fold CV on training data only), and dynamically selects the best model by **PR-AUC**.
- **Explainability & Registry (`feature_importance.py`, `shap_explainer.py`, `model_registry.py`):** Extracts feature rankings, computes SHAP explanations on a representative validation sample (`n=1,000`), serializes versioned artifacts under `models/`, and generates `reports/phase3/test_predictions.csv`.

### Commands to Run (Phase 3)

```powershell
# Run full Phase 3 pipeline (baseline -> tune -> evaluate -> final)
.venv\Scripts\python.exe src/run_training.py

# Or run individual stages
.venv\Scripts\python.exe src/run_training.py --mode baseline
.venv\Scripts\python.exe src/run_training.py --mode tune
.venv\Scripts\python.exe src/run_training.py --mode evaluate
.venv\Scripts\python.exe src/run_training.py --mode final
```

### Phase 3 Artifacts & Known Limitations

- **Models:** `models/candidates/`, `models/best_model/best_model.joblib`, `models/preprocessors/fitted_preprocessor.joblib`, `models/metadata/`
- **Reports & Figures:** `reports/phase3/` and `reports/figures/phase3/`
- **Known Limitations:** SHAP values and feature importance reflect associative predictive contributions, not causal relationships. Probability thresholds should be calibrated to business FN/FP cost ratios before production deployment.

---

## Phase 4: Model Deployment & Full-Stack Integration

### Architecture

- **Frontend (`apps/frontend`):** React 19 + Vite + React Router + Vanilla CSS (`Outfit` & `Plus Jakarta Sans`, warm ivory & deep green fintech theme).
- **Backend (`apps/backend`):** Node.js + Express.js + Mongoose (MongoDB Atlas), JWT + bcrypt authentication, rate limiting, audit logging, and private ML service client.
- **ML Inference Service (`apps/ml-service`):** Python 3.11 + FastAPI + Uvicorn serving the Phase 3 `lightgbm` (`v1.0.0`) pipeline and SHAP explainer with `X-ML-Service-Key` authentication.
- **Deployment Configs (`deploy/`):** PM2 (`deploy/pm2/ecosystem.config.cjs`), systemd (`deploy/systemd/arthnirikshan-ml.service`), Nginx (`deploy/nginx/arthnirikshan.conf`), Vercel (`apps/frontend/vercel.json`).

### Local Run Commands

```powershell
# 1. Start FastAPI ML Service
Set-Location apps/ml-service
..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000

# 2. Start Node.js Backend
Set-Location apps/backend
npm run dev

# 3. Start React Frontend
Set-Location apps/frontend
npm run dev
```

### Phase 4 Test Commands

```powershell
.\.venv\Scripts\python.exe -m pytest apps/ml-service/tests/ -v
Set-Location apps/backend; npm test
Set-Location apps/frontend; npm test; npm run build
```

---

## Phase 5: Advanced Analytics, Responsible AI & Production Hardening

- **Advanced Analytics (`/analytics`):** User-scoped risk distribution, daily/weekly/monthly assessment trends, SHAP feature insights, and formula-safe CSV export.
- **Responsible AI (`src/modeling/fairness_audit.py`, `/responsible-ai`):** Group-level fairness evaluation across age, gender, income, income type, and family status (`reports/phase5/fairness_audit_report.md`).
- **Feature Coverage & Reliability (`src/modeling/feature_coverage_audit.py`):** Evaluates full-feature vs applicant-form-only performance and surfaces coverage categories & reliability warnings on predictions.
- **Model Monitoring & Drift (`apps/ml-service/app/monitoring/`, `/model-monitoring`):** Tracks latency (avg/p50/p95), error rates, coverage, and PSI/KS/Chi-square drift against `reports/phase5/drift_baseline.json`.
- **Governance Docs:** `docs/DATA_GOVERNANCE.md`, `docs/RESPONSIBLE_AI_POLICY.md`, `docs/MODEL_MONITORING.md`, `docs/PHASE5_ARCHITECTURE.md`, `docs/PHASE5_OPERATIONS_GUIDE.md`.

---

## Phase 6: Production Deployment & Cloud Infrastructure

- **Model Readiness Gate (`src/modeling/train_applicant_form_model.py`):** Evaluates a dedicated 37-feature applicant-form model against the 220-feature Phase 3 model (`reports/phase6/model_readiness_report.md`).
- **Deployment Configs (`deploy/`):** PM2 (`deploy/pm2/ecosystem.config.cjs`), systemd (`deploy/systemd/arthnirikshan-ml.service`), Nginx (`deploy/nginx/arthnirikshan.conf`), Vercel (`apps/frontend/vercel.json`), VPS/backup/health scripts (`deploy/scripts/`).
- **CI/CD (`.github/workflows/ci-cd.yml`):** Automated Python, Node.js Backend, and React Frontend tests + build before protected VPS deployment.
- **Phase 6 Docs (`docs/`):** `PHASE6_DEPLOYMENT_GUIDE.md`, `VPS_SETUP_GUIDE.md`, `PRODUCTION_ENVIRONMENT.md`, `CI_CD_GUIDE.md`, `BACKUP_RECOVERY_GUIDE.md`, `PRODUCTION_MONITORING.md`.
