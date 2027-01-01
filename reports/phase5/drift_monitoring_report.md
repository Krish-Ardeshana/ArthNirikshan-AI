# ArthNirikshan AI — Phase 5 Data Drift Baseline & Monitoring Report

- **Reference Dataset:** `data/processed/train_final.parquet` (50,000 sampled rows)
- **PSI Thresholds:** Stable (`< 0.1`), Warning (`0.1–0.25`), Significant Drift (`>= 0.25`)

## Monitored Numeric Reference Features
| Feature | Mean | Std | Missing Rate |
|---|---:|---:|---:|
| AMT_INCOME_TOTAL | 170259.1525 | 537214.8849 | 0.0000 |
| AMT_CREDIT | 597746.3167 | 399913.3231 | 0.0000 |
| AMT_ANNUITY | 27113.5159 | 14495.0494 | 0.0000 |
| AGE_YEARS | 43.9075 | 11.9665 | 0.0000 |
| EMPLOYMENT_YEARS | 6.5382 | 6.3700 | 0.1799 |
| EXT_SOURCE_MEAN | 0.5092 | 0.1497 | 0.0006 |
| CREDIT_TO_INCOME | 3.9638 | 2.6658 | 0.0000 |
| ANNUITY_TO_INCOME | 0.1815 | 0.0943 | 0.0000 |

## Governance Distinction
- **Input Data Drift:** Shift in applicant feature distributions (PSI / KS / Chi-square).
- **Prediction Drift:** Shift in predicted default probability distribution.
- **Actual Performance Degradation:** Requires labeled ground-truth repayment outcomes (cannot be inferred from input drift alone).