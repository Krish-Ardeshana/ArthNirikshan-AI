# ArthNirikshan AI — Phase 6 Deployment Guide (No Docker)

## 1. Architecture Summary
- **Frontend (Vercel):** React 19 + Vite (`apps/frontend`, `dist/`), HTTPS, SPA fallback (`vercel.json`).
- **Backend (Ubuntu 24.04 VPS):** Node.js + Express (`apps/backend`), PM2 (`deploy/pm2/ecosystem.config.cjs`), Nginx reverse proxy (`deploy/nginx/arthnirikshan.conf`).
- **ML Service (Same VPS, Private):** Python 3.11 + FastAPI (`127.0.0.1:8000`), systemd (`deploy/systemd/arthnirikshan-ml.service`), SHA-256 artifact check.
- **Database:** MongoDB Atlas (separate dev/staging/prod databases, IP allowlist restricted to VPS static IP).

## 2. Step-by-Step Deployment
1. Provision VPS via `deploy/scripts/vps_bootstrap.sh`.
2. Clone repository into `/opt/arthnirikshan-ai` and create `.venv` (`python3.11 -m venv .venv`).
3. Install Python ML dependencies and configure `apps/ml-service/.env`.
4. Install `deploy/systemd/arthnirikshan-ml.service` and start via `sudo systemctl enable --now arthnirikshan-ml`.
5. Configure `apps/backend/.env` and start via `pm2 start deploy/pm2/ecosystem.config.cjs --env production && pm2 save`.
6. Configure Nginx (`deploy/nginx/arthnirikshan.conf`), test with `sudo nginx -t`, and issue Let's Encrypt SSL via `sudo certbot --nginx -d api.your-domain.com`.
7. Deploy `apps/frontend` to Vercel with `VITE_API_BASE_URL=https://api.your-domain.com/api`.
