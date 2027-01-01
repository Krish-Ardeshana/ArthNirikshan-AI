# ArthNirikshan AI — Phase 5 Advanced Explainability Report

## Implementation
- **Global Explanations:** Phase 3 SHAP summary (`reports/phase3/shap_summary.csv`) and Top-20 global importance plots (`reports/figures/phase3/shap/`).
- **Individual Applicant Explanations:** FastAPI `ShapExplainerService` (`apps/ml-service/app/explainability/shap_service.py`) uses `shap.TreeExplainer` on the exact deployed `lightgbm` (`v1.0.0`) pipeline and maps transformed feature names to human-readable descriptions from `reports/feature_dictionary.csv`.
- **Aggregated Feature Insights:** `GET /api/analytics/feature-insights` aggregates actual SHAP contributions across authorized user assessments and renders them in `/analytics`.
- **Graceful Degradation:** When SHAP fails or is unavailable, `/predict` returns `explanation_status: "unavailable"` with an empty list instead of fabricating explanations.

## Limitations
- SHAP values measure associative model feature contributions, not causal effects on loan default.
- When historical bureau/payment features are median-imputed (`Limited Feature Coverage`), SHAP attributions reflect those imputed baseline values alongside user-supplied inputs.
