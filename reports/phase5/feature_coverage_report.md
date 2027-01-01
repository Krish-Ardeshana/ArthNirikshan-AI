# ArthNirikshan AI — Phase 5 Feature Coverage & Prediction Reliability Report

- **Full Model Features:** 220
- **Applicant-Form Available Features:** 37 (16.8%)
- **Median-Imputed Historical Features:** 183

## Validation Comparison (n = 61,503 holdout applicants)

| Mode | PR-AUC | ROC-AUC | Brier Score | Log Loss | Mean Pred Prob |
|---|---:|---:|---:|---:|---:|
| Full 220 Features | 0.3860 | 0.8606 | 0.1604 | 0.4877 | 0.3682 |
| Applicant Form Only | 0.2537 | 0.7651 | 0.1639 | 0.5013 | 0.3684 |

## Key Findings
- **PR-AUC Drop:** `0.1322`
- **ROC-AUC Drop:** `0.0955`
- **Mean Absolute Probability Shift:** `0.0857`

## Operational Recommendation
- Applicant-form-only predictions incur measurable discrimination loss because 183 historical bureau/payment features are median-imputed. Predictions under Limited Feature Coverage must display a reliability warning, and a dedicated applicant-form-only model should be trained in a future phase if bureau integrations are unavailable.