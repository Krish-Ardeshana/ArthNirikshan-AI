# ArthNirikshan AI — Data Governance Policy

- **Data Collection:** Only applicant attributes required for credit-risk estimation are stored in `applicants` and `assessments`. Raw identity documents are not collected.
- **Data Usage:** Assessment inputs are used solely for ML risk scoring, SHAP explainability, and authorized user analytics.
- **Data Retention:** `model_monitoring` and `prediction_monitoring` collections enforce a 90-day MongoDB TTL index.
- **Deletion Behavior:** Users can delete their own assessments via `DELETE /api/assessments/:id`, logged to `audit_logs`.
- **Prediction Disclaimers:** All outputs are statistical risk estimates, never automated lending decisions.
