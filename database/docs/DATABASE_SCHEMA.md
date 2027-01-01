# ArthNirikshan AI — MongoDB Atlas Database Schema

Canonical Mongoose schemas live in `backend/node-api/src/models/` and are re-exported in `database/schemas/`.

- `users`: `name`, `email` (unique), `passwordHash`, `role`, `isActive`, `preferences`, timestamps.
- `applicants`: `userId`, `applicantReference`, `applicantProfile`, `employmentDetails`, `financialDetails`, `householdDetails`, timestamps.
- `assessments`: `userId`, `applicantId`, `assessmentReference` (unique), `inputFeatures`, `predictionProbability`, `riskCategory`, `decisionThreshold`, `modelVersion`, `modelName`, `explanationStatus`, `predictionExplanation`, `featureCoverage`, `disclaimer`, `status`, `createdAt`.
- `model_versions`: `version` (unique), `modelName`, `modelType`, `validationMetrics`, `deploymentStatus`, `createdAt`.
- `audit_logs`: `userId`, `action`, `resourceType`, `resourceId`, `requestId`, `timestamp`.
- `model_monitoring`: `modelVersion`, `windowType`, `timestamp` (90-day TTL), `requestCount`, `successfulPredictions`, `failedPredictions`, `averageLatency`, `p95Latency`, `explanationSuccessRate`.
- `prediction_monitoring`: `modelVersion`, `timestamp` (90-day TTL), `predictionProbability`, `riskCategory`, `featureCoverage`, `requestStatus`.
