# ArthNirikshan AI — Model Monitoring & Drift Guide

- **Operational Metrics:** `apps/ml-service/app/monitoring/metrics_tracker.py` tracks request volume, latency (avg, p50, p95), error rate, SHAP availability, and feature coverage.
- **Drift Detection:** `apps/ml-service/app/monitoring/drift_detector.py` compares production inputs against `reports/phase5/drift_baseline.json` using PSI (`<0.10` Stable, `0.10–0.25` Warning, `>=0.25` Significant Drift), KS tests, and Chi-square tests.
- **Distinction:** Input drift and prediction drift do not automatically prove accuracy degradation; ground-truth repayment labels are required to measure true performance shifts.
