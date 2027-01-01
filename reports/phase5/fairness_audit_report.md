# ArthNirikshan AI — Phase 5 Responsible AI & Fairness Audit Report

- **Validation Samples Evaluated:** 61,503 (20% stratified holdout)
- **Decision Threshold:** 0.50

## 1. Attribute-Level Fairness Indicators

| Attribute | Groups | Demographic Parity Diff | Equal Opportunity Diff | Equalized Odds Diff | Max Calibration Gap |
|---|---:|---:|---:|---:|---:|
| AGE_GROUP | 4 | 0.3283 | 0.2838 | 0.2996 | 0.3586 |
| CODE_GENDER | 2 | 0.1338 | 0.1093 | 0.1171 | 0.3208 |
| INCOME_BRACKET | 4 | 0.0769 | 0.0150 | 0.0737 | 0.2990 |
| NAME_INCOME_TYPE | 4 | 0.1970 | 0.2257 | 0.2257 | 0.3120 |
| NAME_FAMILY_STATUS | 5 | 0.1640 | 0.1718 | 0.1718 | 0.3173 |

## 2. Statistical Limitations & Governance Notes
- Historical dataset labels reflect past lending outcomes and may embed historical selection bias.
- Protected attributes must never be used to automatically approve or reject real-world loans.
- Observed disparities require domain investigation rather than blind feature deletion.