# ArthNirikshan AI — Phase 6 Model Readiness Gate Report

- **Generated (UTC):** 2027-01-01T03:59:00.398744+00:00
- **Applicant-Form Feature Count:** 37 of 220
- **Readiness Decision:** `STAGING_GATED`

## 1. Dedicated 37-Feature Applicant-Form Model Comparison (20% Holdout Validation)

| Model | PR-AUC | ROC-AUC | Precision | Recall | F1 | Brier | Log Loss | Train (s) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| xgboost | 0.2485 | 0.7575 | 0.1697 | 0.6765 | 0.2714 | 0.1927 | 0.5672 | 22.12 |
| lightgbm | 0.2473 | 0.7580 | 0.1667 | 0.6775 | 0.2676 | 0.1928 | 0.5658 | 8.55 |
| random_forest | 0.2301 | 0.7474 | 0.1927 | 0.5529 | 0.2858 | 0.1623 | 0.4993 | 53.81 |
| logistic_regression | 0.2292 | 0.7455 | 0.1588 | 0.6755 | 0.2571 | 0.2041 | 0.5947 | 9.99 |

## 2. Comparison Against 220-Feature Deployed Model
- **Full 220-Feature Model:** PR-AUC=`0.3860`, ROC-AUC=`0.8606`
- **220-Feature Model (with 183 median-imputed):** PR-AUC=`0.2537`, ROC-AUC=`0.7651`
- **Best Dedicated 37-Feature Model (`xgboost`):** PR-AUC=`0.2485`, ROC-AUC=`0.7575`

## 3. Deployment Gate Policy
- Because the 37-feature applicant form lacks credit bureau, installment payment, and prior loan histories, predictive discrimination (PR-AUC) remains materially lower than the 220-feature model.
- **Action:** Deploy the public platform in **staging/decision-support mode** with explicit `Limited Feature Coverage` warnings and non-decision disclaimers. Do not represent applicant-form-only scores as standalone lending approvals or rejections.