import mongoose from "mongoose";

const modelVersionSchema = new mongoose.Schema(
  {
    version: { type: String, required: true, unique: true },
    modelName: { type: String, required: true },
    modelType: { type: String, required: true },
    validationMetrics: { type: mongoose.Schema.Types.Mixed, default: {} },
    deploymentStatus: { type: String, enum: ["active", "archived"], default: "active" },
  },
  { timestamps: { createdAt: true, updatedAt: false } }
);

export const ModelVersion = mongoose.model("ModelVersion", modelVersionSchema);
