# ArthNirikshan AI — Production Environment & Secrets Guide

- **Frontend (Vercel):** `VITE_API_BASE_URL=https://api.your-domain.com/api`
- **Backend (`apps/backend/.env`):** `NODE_ENV=production`, `PORT=5000`, `MONGODB_URI`, `JWT_SECRET`, `ML_SERVICE_URL=http://127.0.0.1:8000`, `ML_SERVICE_SECRET`, `FRONTEND_URL=https://your-frontend.vercel.app`
- **ML Service (`apps/ml-service/.env`):** `HOST=127.0.0.1`, `PORT=8000`, `ML_MODEL_PATH`, `MODEL_METADATA_PATH`, `ML_SERVICE_SECRET`, optional `MODEL_SHA256`

> Never commit `.env` files or use example secrets in production. Rotate secrets via `openssl rand -hex 32`.
