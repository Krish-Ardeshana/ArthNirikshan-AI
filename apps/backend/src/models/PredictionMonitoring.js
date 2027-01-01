import mongoose from "mongoose";

const predictionMonitoringSchema = new mongoose.Schema(
  {
    modelVersion: { type: String, required: true, index: true },
    timestamp: { type: Date, default: Date.now, index: true },
    predictionProbability: { type: Number, required: true, min: 0, max: 1 },
    riskCategory: { type: String, required: true },
    featureCoverage: {
      coverageRatio: { type: Number, default: 0 },
      coverageCategory: { type: String, default: "Limited Feature Coverage" },
    },
    requestStatus: { type: String, enum: ["success", "failed"], default: "success" },
  },
  { versionKey: false }
);

predictionMonitoringSchema.index({ timestamp: 1 }, { expireAfterSeconds: 90 * 24 * 60 * 60 });

export const PredictionMonitoring = mongoose.model("PredictionMonitoring", predictionMonitoringSchema);
