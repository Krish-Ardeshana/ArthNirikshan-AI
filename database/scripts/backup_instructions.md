# MongoDB Atlas Backup & Recovery Instructions

- **Automated Backups:** Run `deploy/scripts/backup_mongodb.sh` with `MONGODB_URI` set in the environment.
- **Atlas Snapshots:** Enable continuous/scheduled snapshots in MongoDB Atlas.
- **Local Test Restore:**
  ```bash
  mongorestore --uri="$STAGING_MONGODB_URI" --gzip --archive=database/backups/mongodb_backup.archive.gz
  ```
- Never commit `.archive.gz` or database dumps to Git.
