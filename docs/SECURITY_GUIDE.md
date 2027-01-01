# ArthNirikshan AI — Security & Privacy Guide

- **Password Security:** `bcryptjs` with cost factor 12; password hashes and reset tokens are stripped from all API responses.
- **Authentication:** Signed JWT tokens with configurable expiration (`JWT_EXPIRES_IN`).
- **Private ML Service:** FastAPI binds to `127.0.0.1:8000` and enforces constant-time `X-ML-Service-Key` verification (`hmac.compare_digest`).
- **Rate Limiting & Headers:** `express-rate-limit` on `/api` (200/15m) and `/api/auth` (30/15m), `helmet` security headers, strict `CORS` origin, and `256kb` JSON payload limit.
- **Ownership Isolation:** Every assessment query filters by `{ _id, userId: req.user._id }` to prevent cross-user data access.
- **Error Sanitization:** Stack traces and internal filesystem paths are never returned in production responses.
- **Audit Logging:** Registration, login, logout, password changes, and assessment creation/deletion are logged to `audit_logs` with `X-Request-Id` correlation IDs.
