# ArthNirikshan AI — Production Monitoring Guide

- **Readiness Probes:** `deploy/scripts/health_check.sh` checks `http://127.0.0.1:8000/health/ready` and `http://127.0.0.1:5000/api/health/ready`.
- **Backend & ML Logs:** `pm2 logs arthnirikshan-backend` and `journalctl -u arthnirikshan-ml -f` (structured JSON/timestamps with `X-Request-Id` correlation IDs; no passwords, JWTs, or raw applicant PII logged).
- **Dashboard:** Authenticated analysts can monitor latency, error rates, coverage, and drift thresholds at `/model-monitoring`.
