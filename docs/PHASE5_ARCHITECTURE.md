# ArthNirikshan AI — Phase 5 Architecture & Operations Guide

## New Phase 5 Components
- **Frontend:** Lazy-loaded `/analytics`, `/model-monitoring`, and `/responsible-ai` routes; enhanced `AssessmentResultPage` with feature-coverage badges and reliability warnings.
- **Backend:** `/api/analytics/*`, `/api/monitoring/summary`, `/api/responsible-ai/fairness`, `/api/health`, `/api/health/ready`, graceful `SIGINT`/`SIGTERM` shutdown, `ModelMonitoring` and `PredictionMonitoring` collections.
- **ML Service:** `app/monitoring/metrics_tracker.py`, `app/monitoring/drift_detector.py`, `GET /monitoring/metrics`, and coverage categorization in `feature_mapper.py`.

## Operations Commands
- Run Fairness Audit: `.venv\Scripts\python.exe src/modeling/fairness_audit.py`
- Run Feature Coverage Audit: `.venv\Scripts\python.exe src/modeling/feature_coverage_audit.py`
- Rebuild Drift Baseline: `.venv\Scripts\python.exe apps/ml-service/app/monitoring/drift_detector.py`
- Run Benchmark: `.venv\Scripts\python.exe src/modeling/benchmark_ml_service.py`
