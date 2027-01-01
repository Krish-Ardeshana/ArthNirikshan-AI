# ArthNirikshan AI — MongoDB Database Schema

Database: **MongoDB Atlas** (Mongoose ODM).

1. **`users`**: `name`, `email` (unique index), `passwordHash`, `role` (`analyst` | `admin`), `isActive`, `resetTokenHash`, `resetTokenExpiresAt`, `preferences`, `createdAt`, `updatedAt`.
2. **`applicants`**: `userId` (indexed), `applicantReference`, `applicantProfile`, `employmentDetails`, `financialDetails`, `householdDetails`, `createdAt`, `updatedAt`.
3. **`assessments`**: `userId` (indexed), `applicantId`, `assessmentReference` (unique), `inputFeatures`, `predictionProbability`, `riskCategory`, `decisionThreshold`, `modelVersion`, `modelName`, `explanationStatus`, `predictionExplanation`, `featureCoverage`, `disclaimer`, `status`, `createdAt`. Compound indexes on `(userId, createdAt)` and `(userId, riskCategory, createdAt)`.
4. **`model_versions`**: `version` (unique), `modelName`, `modelType`, `validationMetrics`, `deploymentStatus`, `createdAt`.
5. **`audit_logs`**: `userId` (indexed), `action`, `resourceType`, `resourceId`, `requestId`, `timestamp`.
