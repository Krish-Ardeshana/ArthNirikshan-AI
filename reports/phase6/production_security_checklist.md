# ArthNirikshan AI — Phase 6 Production Security Checklist

- [x] **No Docker / docker-compose used**
- [x] **JWT & bcrypt password hashing implemented & tested**
- [x] **Rate limiting (`express-rate-limit` + Nginx `limit_req_zone`) configured**
- [x] **CORS restricted to `FRONTEND_URL` & `helmet` headers enabled**
- [x] **ML Service bound privately to `127.0.0.1:8000` with `X-ML-Service-Key` auth**
- [x] **Model artifact SHA-256 checksum verification supported (`MODEL_SHA256`)**
- [x] **`.env` files excluded from Git; zero hardcoded secrets in source**
- [ ] **Operator Action:** Configure production secrets in Vercel, VPS `.env` files, and GitHub Actions Secrets
- [ ] **Operator Action:** Enable UFW firewall & Let's Encrypt HTTPS on live VPS
- [ ] **Operator Action:** Restrict MongoDB Atlas IP allowlist to VPS static IP

*Note: This is an engineering verification checklist, not a third-party security certification.*
