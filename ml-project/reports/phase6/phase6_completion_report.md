# ArthNirikshan AI — Phase 6 Completion Report

- **Model Readiness Gate:** `STAGING_GATED` (`reports/phase6/model_readiness_report.md`). Dedicated 37-feature `xgboost` achieved `PR-AUC=0.2485`, `ROC-AUC=0.7575` vs 220-feature `lightgbm` `PR-AUC=0.3860`, `ROC-AUC=0.8606`.
- **Deployment Configurations:** PM2, systemd, Nginx, Vercel, VPS bootstrap, MongoDB/model backup, health check, and GitHub Actions CI/CD created under `deploy/` and `.github/workflows/ci-cd.yml`.
- **Verification Distinction:**
  - *Verified Locally:* All Python ML/API tests, Node.js backend tests, React frontend tests, Vite production build, SHA-256 model checksum verification, and `/health/ready` probes.
  - *Pending Operator Provisioning:* Live Ubuntu 24.04 VPS, MongoDB Atlas production URI, Vercel project deployment, custom domain DNS, and Let's Encrypt SSL.
