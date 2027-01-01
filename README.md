# ArthNirikshan AI

> **Smarter Lending. Deeper Financial Insights.**

**ArthNirikshan AI** is an intelligent Credit Risk and Loan Default Prediction platform built on the Kaggle **Home Credit Default Risk** dataset, structured into clearly separated **Frontend**, **Backend**, **Database**, and **ML Project** layers.

---

## Project Architecture

```text
ArthNirikshan-AI/
├── frontend/                   # React 19 + Vite + Vanilla CSS SPA
├── backend/
│   ├── node-api/               # Node.js + Express.js API Gateway & Auth
│   └── ml-service/             # Python 3.11 + FastAPI ML & SHAP Service
├── database/                   # MongoDB Atlas schemas, indexes, seeds & scripts
├── ml-project/                 # Data preprocessing, training, evaluation, notebooks & reports
│   ├── data/
│   ├── models/
│   ├── notebooks/
│   ├── reports/
│   ├── src/
│   └── requirements.txt
├── deploy/                     # PM2, systemd, Nginx, VPS & backup scripts (No Docker)
├── docs/                       # Architecture, API, Security, Governance & Deployment docs
├── scripts/
└── tests/                      # ML & Responsible AI test suites
```

---

## Independent Layer Setup & Commands

### 1. Frontend (`frontend/`)
```powershell
Set-Location frontend
npm install
npm run dev       # Local dev server (http://localhost:5173)
npm test          # Vitest component tests
npm run build     # Production Vite build (dist/)
```
- Environment template: `frontend/.env.example` (`VITE_API_BASE_URL`)

### 2. Node.js Backend (`backend/node-api/`)
```powershell
Set-Location backend/node-api
npm install
npm test          # Node test runner + Supertest
npm start         # Production Express server (port 5000)
```
- Environment template: `backend/node-api/.env.example` (`MONGODB_URI`, `JWT_SECRET`, `ML_SERVICE_URL`, `ML_SERVICE_SECRET`, `FRONTEND_URL`)

### 3. Python ML Service (`backend/ml-service/`)
```powershell
Set-Location backend/ml-service
..\..\.venv\Scripts\python.exe -m pip install -r requirements.txt
..\..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
..\..\.venv\Scripts\python.exe -m pytest tests/ -v
```
- Environment template: `backend/ml-service/.env.example` (`ML_MODEL_PATH`, `MODEL_METADATA_PATH`, `ML_SERVICE_SECRET`)

### 4. Database (`database/` — MongoDB Atlas)
```powershell
node database/scripts/verify_connection.js
node database/scripts/database_health.js
node database/indexes/create_indexes.js
node database/seeds/seed_development.js
```

### 5. ML Training & Auditing (`ml-project/`)
```powershell
.\.venv\Scripts\python.exe ml-project/src/verify_dataset.py
.\.venv\Scripts\python.exe ml-project/src/run_preprocessing.py
.\.venv\Scripts\python.exe ml-project/src/run_training.py
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

---

## Environment & URL Security

See [docs/ENVIRONMENT_SETUP.md](docs/ENVIRONMENT_SETUP.md) for the complete environment variable reference, MongoDB Atlas least-privilege setup, Vercel/VPS configuration, and secret rotation procedures.
