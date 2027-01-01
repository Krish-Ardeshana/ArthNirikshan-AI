import dotenv from "dotenv";
import mongoose from "mongoose";
import path from "path";
import { fileURLToPath } from "url";
import { User } from "../schemas/users.schema.js";
import { Applicant } from "../schemas/applicants.schema.js";
import { Assessment } from "../schemas/assessments.schema.js";
import { ModelVersion } from "../schemas/model_versions.schema.js";
import { AuditLog } from "../schemas/audit_logs.schema.js";
import { ModelMonitoring } from "../schemas/model_monitoring.schema.js";
import { PredictionMonitoring } from "../schemas/prediction_monitoring.schema.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: path.resolve(__dirname, "../../backend/node-api/.env") });

async function createAllIndexes() {
  const uri = process.env.MONGODB_URI;
  if (!uri) {
    throw new Error("MONGODB_URI is required in environment or backend/node-api/.env");
  }

  await mongoose.connect(uri, { serverSelectionTimeoutMS: 8000 });
  const models = [User, Applicant, Assessment, ModelVersion, AuditLog, ModelMonitoring, PredictionMonitoring];
  for (const model of models) {
    await model.createIndexes();
    console.log(`Indexes synced for collection: ${model.collection.name}`);
  }
  await mongoose.disconnect();
}

createAllIndexes().catch((err) => {
  console.error("Index creation failed:", err.message);
  process.exit(1);
});
