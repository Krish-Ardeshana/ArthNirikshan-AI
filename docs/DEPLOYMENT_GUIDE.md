# ArthNirikshan AI — Production Deployment Guide (No Docker)

## 1. Frontend (Vercel)
- Root directory: `apps/frontend`
- Build command: `npm run build`
- Output directory: `dist`
- Environment variable: `VITE_API_BASE_URL=https://api.arthnirikshan.example.com/api`
- SPA fallback configured in `apps/frontend/vercel.json`.

## 2. Python FastAPI ML Service (Linux VPS + systemd)
- Create Python 3.11 venv and install `apps/ml-service/requirements.txt`.
- Configure `apps/ml-service/.env` from `.env.example` (`HOST=127.0.0.1`, `PORT=8000`).
- Install `deploy/systemd/arthnirikshan-ml.service` to `/etc/systemd/system/`, enable and start via `systemctl`.

## 3. Node.js Backend (Linux VPS + PM2 + Nginx)
- Install dependencies in `apps/backend` (`npm ci --omit=dev`).
- Configure `apps/backend/.env` from `.env.example` with MongoDB Atlas URI, JWT secret, and `ML_SERVICE_SECRET`.
- Start with `pm2 start deploy/pm2/ecosystem.config.cjs --env production`.
- Configure Nginx using `deploy/nginx/arthnirikshan.conf` and Certbot for Let's Encrypt HTTPS.

## 4. MongoDB Atlas
- Restrict Network Access IP allowlist to the VPS static IP.
- Use a least-privilege database user (`readWrite` on `arthnirikshan` DB only).
- Enable automated Atlas continuous/scheduled snapshots.

## 5. Monitoring & Recovery
- Check ML service: `systemctl status arthnirikshan-ml` and `curl http://127.0.0.1:8000/health`.
- Check Backend: `pm2 status` and `curl https://api.arthnirikshan.example.com/health`.
