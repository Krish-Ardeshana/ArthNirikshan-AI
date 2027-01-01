# ArthNirikshan AI — Phase 4 System Architecture

## Overview

ArthNirikshan AI uses a 3-tier decoupled architecture (no Docker):

1. **Frontend (`apps/frontend`):** React 19 + Vite SPA hosted on Vercel.
2. **Backend API (`apps/backend`):** Node.js + Express.js API gateway on Linux VPS (PM2 + Nginx), connected to **MongoDB Atlas**.
3. **ML Inference Service (`apps/ml-service`):** Python 3.11 + FastAPI + Uvicorn bound privately to `127.0.0.1:8000` (systemd), serving the Phase 3 `lightgbm` (`v1.0.0`) pipeline and SHAP explainer.

```text
React 19 SPA (Vercel)
   │  HTTPS + JWT Bearer Token
   ▼
Nginx Reverse Proxy ──► Node.js / Express API (127.0.0.1:5000) ──► MongoDB Atlas
                              │
                              │  Private HTTP + X-ML-Service-Key
                              ▼
                        FastAPI ML Service (127.0.0.1:8000)
                              │
                              ▼
                        Phase 3 LightGBM + SHAP (models/best_model/)
```
