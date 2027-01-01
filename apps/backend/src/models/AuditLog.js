import mongoose from "mongoose";

const auditLogSchema = new mongoose.Schema(
  {
    userId: { type: mongoose.Schema.Types.ObjectId, ref: "User", default: null, index: true },
    action: { type: String, required: true, trim: true },
    resourceType: { type: String, required: true, trim: true },
    resourceId: { type: String, default: null },
    requestId: { type: String, required: true },
    timestamp: { type: Date, default: Date.now, index: true },
  },
  { versionKey: false }
);

export const AuditLog = mongoose.model("AuditLog", auditLogSchema);
