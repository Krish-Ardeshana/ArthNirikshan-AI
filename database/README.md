# ArthNirikshan AI — Database Layer (MongoDB Atlas)

This directory contains independent MongoDB Atlas schema references, index management, development seeds, and operational health/backup scripts.

## Scripts (run from `backend/node-api` or with `NODE_PATH` resolving `mongoose`)
- Verify connection: `node database/scripts/verify_connection.js`
- Check collections: `node database/scripts/database_health.js`
- Sync indexes: `node database/indexes/create_indexes.js`
- Seed development data: `node database/seeds/seed_development.js`
