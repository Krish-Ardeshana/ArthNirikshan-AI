# ArthNirikshan AI — Backup & Disaster Recovery Guide

1. **Automated Backups:** Schedule `deploy/scripts/backup_mongodb.sh` via cron (`0 2 * * *`) to dump MongoDB Atlas (`mongodump --gzip`) and archive `models/best_model`, `models/preprocessors`, and `models/metadata` with 14-day retention.
2. **Atlas Snapshots:** Enable MongoDB Atlas automated continuous/scheduled snapshots in the Atlas console.
3. **Restoration Test:** Verify restore into a staging database (`mongorestore --gzip --archive=... --nsFrom="prod.*" --nsTo="staging.*"`) before relying on any backup.
