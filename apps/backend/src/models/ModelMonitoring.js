import mongoose from "mongoose";

const modelMonitoringSchema = new mongoose.Schema(
  {
    modelVersion: { type: String, required: true, index: true },
    windowType: { type: String, enum: ["hourly", "daily", "weekly"], default: "daily" },
    timestamp: { type: Date, default: Date.now, index: true },
    requestCount: { type: Number, default: 0 },
    successfulPredictions: { type: Number, default: 0 },
    failedPredictions: { type: Number, default: 0 },
    averageLatency: { type: Number, default: 0 },
    p95Latency: { type: Number, default: 0 },
    explanationSuccessRate: { type: Number, default: 0 },
  },
  { versionKey: false }
);

// Configurable 90-day retention TTL
modelMonitoringSchema.index({ timestamp: 1 }, { expireAfterSeconds: 90 * 24 * 60 * 60 });

export const ModelMonitoring = mongoose.model("ModelMonitoring", modelMonitoringSchema);
