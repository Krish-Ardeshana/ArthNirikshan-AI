# ArthNirikshan AI — API Documentation

## Node.js Backend (`/api`)

### Authentication
- `POST /api/auth/register` — `{ name, email, password }` -> `201 { token, user }`
- `POST /api/auth/login` — `{ email, password }` -> `200 { token, user }`
- `POST /api/auth/logout` — Requires JWT -> `200`
- `GET /api/auth/me` — Requires JWT -> `200 { user }`
- `POST /api/auth/forgot-password` — `{ email }` -> `200`
- `POST /api/auth/reset-password` — `{ token, newPassword }` -> `200`
- `POST /api/auth/change-password` — Requires JWT -> `200`

### Assessments (JWT Required, User-Scoped)
- `POST /api/assessments` — Validates 7-section applicant form, calls FastAPI `/predict`, persists `Applicant`, `Assessment`, and `AuditLog`.
- `GET /api/assessments` — Supports `page`, `limit`, `search`, `riskCategory`, `sortBy`, `startDate`, `endDate`.
- `GET /api/assessments/:id` — Returns assessment owned by authenticated user (`404` otherwise).
- `DELETE /api/assessments/:id` — Deletes assessment owned by authenticated user.
- `GET /api/dashboard/summary` — Returns user assessment count, average probability, risk distribution, recent 5 assessments, and ML model metadata.

## FastAPI ML Service (`127.0.0.1:8000`)
- `GET /health` — Public health status.
- `GET /model/info` — Requires `X-ML-Service-Key`. Returns model version, feature count, validation metrics.
- `POST /predict` — Requires `X-ML-Service-Key`. Returns probability, risk category, SHAP explanations, feature coverage, and disclaimer.
- `POST /predict/batch` — Requires `X-ML-Service-Key`. Bounded batch (1–100 items).
