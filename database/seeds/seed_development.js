import dotenv from "dotenv";
import mongoose from "mongoose";
import path from "path";
import { fileURLToPath } from "url";
import { ModelVersion } from "../schemas/model_versions.schema.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: path.resolve(__dirname, "../../backend/node-api/.env") });

async function seedDevelopment() {
  if (process.env.NODE_ENV === "production") {
    throw new Error("Refusing to run development seed in production environment.");
  }
  const uri = process.env.MONGODB_URI;
  if (!uri) {
    throw new Error("MONGODB_URI is required in environment or backend/node-api/.env");
  }

  await mongoose.connect(uri, { serverSelectionTimeoutMS: 8000 });
  await ModelVersion.updateOne(
    { version: "v1.0.0" },
    {
      $setOnInsert: {
        version: "v1.0.0",
        modelName: "lightgbm",
        modelType: "LGBMClassifier",
        validationMetrics: { pr_auc: 0.2859, roc_auc: 0.7865 },
        deploymentStatus: "active",
      },
    },
    { upsert: true }
  );
  console.log("Development seed completed (ModelVersion v1.0.0 ensured).");
  await mongoose.disconnect();
}

seedDevelopment().catch((err) => {
  console.error("Seed failed:", err.message);
  process.exit(1);
});
