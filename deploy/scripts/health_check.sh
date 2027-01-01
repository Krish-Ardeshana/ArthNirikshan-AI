#!/usr/bin/env bash
set -euo pipefail

# Production Health & Readiness Verification Script
curl -fsS http://127.0.0.1:8000/health/ready
echo ""
curl -fsS http://127.0.0.1:5000/api/health/ready
echo ""
echo "All local services report READY."
