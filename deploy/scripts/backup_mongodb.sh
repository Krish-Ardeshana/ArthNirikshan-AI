#!/usr/bin/env bash
set -euo pipefail

# Automated MongoDB Atlas & Model Artifact Backup Script
TIMESTAMP="$(date -u +%Y%m%d_%H%M%S)"
BACKUP_DIR="/var/backups/arthnirikshan/${TIMESTAMP}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"

if [[ -z "${MONGODB_URI:-}" ]]; then
  echo "ERROR: MONGODB_URI environment variable is not set." >&2
  exit 1
fi

mkdir -p "${BACKUP_DIR}"
mongodump --uri="${MONGODB_URI}" --archive="${BACKUP_DIR}/mongodb_${TIMESTAMP}.archive.gz" --gzip
tar -czf "${BACKUP_DIR}/models_${TIMESTAMP}.tar.gz" -C /opt/arthnirikshan-ai ml-project/models/best_model ml-project/models/preprocessors ml-project/models/metadata

echo "Pruning backups older than ${RETENTION_DAYS} days..."
find /var/backups/arthnirikshan -maxdepth 1 -type d -mtime +"${RETENTION_DAYS}" -exec rm -rf {} +
echo "Backup completed: ${BACKUP_DIR}"
