# ArthNirikshan AI — CI/CD Guide

Workflow: `.github/workflows/ci-cd.yml`
1. **Required Checks:** `python-ml-tests` (`pytest tests/ -v`), `backend-tests` (`npm test`), and `frontend-tests-and-build` (`npm test && npm run build`).
2. **Protected Deployment:** `deploy-production` runs on `main` pushes only when all 3 test jobs pass and `vars.ENABLE_VPS_DEPLOY == 'true'`.
3. **Secrets Required:** `VPS_HOST`, `VPS_USER`, `VPS_SSH_KEY`.
4. **Rollback:** `git checkout <previous-commit>` on VPS, `pm2 reload`, `sudo systemctl restart arthnirikshan-ml`, and verify `/health/ready`.
