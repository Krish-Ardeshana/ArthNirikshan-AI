import mongoose from "mongoose";

const explanationItemSchema = new mongoose.Schema(
  {
    feature_name: { type: String, required: true },
    description: { type: String, required: true },
    contribution: { type: Number, required: true },
    direction: { type: String, enum: ["increases_risk", "decreases_risk"], required: true },
  },
  { _id: false }
);

const assessmentSchema = new mongoose.Schema(
  {
    userId: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: true, index: true },
    applicantId: { type: mongoose.Schema.Types.ObjectId, ref: "Applicant", required: true },
    assessmentReference: { type: String, required: true, unique: true, trim: true },
    inputFeatures: { type: mongoose.Schema.Types.Mixed, required: true },
    predictionProbability: { type: Number, required: true, min: 0, max: 1 },
    riskCategory: {
      type: String,
      required: true,
      enum: [
        "Lower Estimated Risk",
        "Moderate Estimated Risk",
        "Elevated Estimated Risk",
        "Higher Estimated Risk",
      ],
    },
    decisionThreshold: { type: Number, required: true, min: 0, max: 1 },
    modelVersion: { type: String, required: true },
    modelName: { type: String, required: true },
    explanationStatus: { type: String, enum: ["available", "unavailable"], default: "available" },
    predictionExplanation: { type: [explanationItemSchema], default: [] },
    featureCoverage: { type: mongoose.Schema.Types.Mixed, default: {} },
    disclaimer: { type: String, required: true },
    status: { type: String, enum: ["completed", "failed"], default: "completed" },
  },
  { timestamps: { createdAt: true, updatedAt: false } }
);

assessmentSchema.index({ userId: 1, createdAt: -1 });
assessmentSchema.index({ userId: 1, riskCategory: 1, createdAt: -1 });

export const Assessment = mongoose.model("Assessment", assessmentSchema);
