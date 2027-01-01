# ArthNirikshan AI — Environment Variables & URL Security Guide

## 1. Environment Variable Reference

### Frontend (`frontend/.env`)
| Variable | Required | Purpose | Public in Browser? |
|---|---|---|---|
| `VITE_API_BASE_URL` | Required in prod (dev defaults to `http://localhost:5000/api`) | Base URL of the Node.js Express API | Yes (`VITE_*`) |

> Never put `MONGODB_URI`, `JWT_SECRET`, or `ML_SERVICE_SECRET` in `VITE_*` variables.

### Node.js Backend (`backend/node-api/.env`)
| Variable | Required | Purpose |
|---|---|---|
| `MONGODB_URI` | Required | MongoDB Atlas connection string |
| `JWT_SECRET` | Required | Signing secret for JWT authentication tokens |
| `ML_SERVICE_SECRET` | Required | Shared secret for private `X-ML-Service-Key` calls to FastAPI |
| `PORT` | Optional (default `5000`) | HTTP listen port |
| `NODE_ENV` | Optional (default `development`) | `development` or `production` |
| `JWT_EXPIRES_IN` | Optional (default `1d`) | JWT expiration window |
| `ML_SERVICE_URL` | Optional (default `http://127.0.0.1:8000`) | Private FastAPI ML service URL |
| `FRONTEND_URL` | Required in prod (dev defaults to `http://localhost:5173`) | Allowed CORS origin(s), comma-separated |
| `ML_REQUEST_TIMEOUT_MS` | Optional (default `15000`) | HTTP timeout for ML inference requests |

### Python FastAPI ML Service (`backend/ml-service/.env`)
| Variable | Required | Purpose |
|---|---|---|
| `ML_SERVICE_SECRET` | Required in prod | Shared secret validated on `/predict`, `/model/info`, `/monitoring/metrics` |
| `ENVIRONMENT` | Optional (default `development`) | `development` or `production` |
| `HOST` | Optional (default `127.0.0.1`) | Bind interface (keep private) |
| `PORT` | Optional (default `8000`) | Bind port |
| `NODE_API_URL` | Optional (default `http://127.0.0.1:5000`) | Backend API reference URL |
| `ML_MODEL_PATH` | Optional (defaults to `ml-project/models/best_model/best_model.joblib`) | Path to serialized model pipeline |
| `MODEL_METADATA_PATH` | Optional | Path to model metadata JSON |
| `FEATURE_NAMES_PATH` | Optional | Path to expected feature list JSON |
| `THRESHOLD_CONFIG_PATH` | Optional | Path to decision threshold config JSON |
| `FEATURE_DICTIONARY_PATH` | Optional | Path to feature dictionary CSV |
| `SRC_ROOT_PATH` | Optional | Path to `ml-project/src` |
| `MODEL_SHA256` | Optional | Expected SHA-256 checksum of `best_model.joblib` |

## 2. MongoDB Atlas Least-Privilege Setup
1. In MongoDB Atlas **Database Access**, create a dedicated user with `readWrite` role scoped **only** to the `arthnirikshan` database (not `atlasAdmin`).
2. In **Network Access**, restrict IP allowlist to your VPS static IP (or developer IP during local testing).

## 3. Vercel & VPS Setup
- **Vercel:** Set `VITE_API_BASE_URL=https://api.your-domain.com/api` in Project Settings → Environment Variables.
- **VPS:** Copy `.env.example` to `.env` inside `backend/node-api/` and `backend/ml-service/` with `chmod 600`.

## 4. Rotating Compromised Secrets
1. Generate new 256-bit secrets (`openssl rand -hex 32`).
2. Rotate MongoDB Atlas user password in Atlas UI first, update `backend/node-api/.env`, restart PM2 (`pm2 reload`).
3. Update `JWT_SECRET` and `ML_SERVICE_SECRET` in both `backend/node-api/.env` and `backend/ml-service/.env`, then restart `arthnirikshan-ml` and PM2.
