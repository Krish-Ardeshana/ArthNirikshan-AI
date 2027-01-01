# ArthNirikshan AI — Phase 5 Security Audit Report

## Scope
Internal security review of the FastAPI ML Service (`apps/ml-service`), Node.js + Express Backend (`apps/backend`), and React 19 Frontend (`apps/frontend`). *Note: This is an internal engineering audit, not a formal third-party security certification.*

## Implemented Controls
- **Authentication:** `bcryptjs` (cost 12), signed JWT with `JWT_EXPIRES_IN`, password hashes & reset tokens excluded from responses.
- **Authorization:** Every assessment and analytics query filters by `userId: req.user._id`; cross-user access returns `404`.
- **Private ML Service:** FastAPI binds to `127.0.0.1:8000` and enforces constant-time `X-ML-Service-Key` (`hmac.compare_digest`).
- **API Hardening:** `helmet` headers, strict `CORS` origin, `express-rate-limit`, `256kb` JSON body limit (`413` on oversized payloads), CSV formula injection escaping, and sanitized error responses.
- **Secrets Management:** `.env` files are gitignored; zero hardcoded credentials in source code.

## Automated Security Test Coverage
Verified in `apps/backend/tests/backend.test.js` and `apps/ml-service/tests/test_ml_service.py`:
- Unauthenticated access to `/api/assessments`, `/api/analytics/overview`, `/api/analytics/export`, `/api/monitoring/summary`, and `/model/info` rejected (`401`).
- Invalid and expired JWT tokens rejected (`401`).
- Cross-user assessment read blocked (`404`).
- Oversized JSON payloads (>256kb) rejected (`413`).
