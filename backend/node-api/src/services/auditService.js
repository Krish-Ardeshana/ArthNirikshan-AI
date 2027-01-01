import { AuditLog } from "../models/AuditLog.js";
import { logger } from "../utils/logger.js";

export async function recordAuditLog({ userId = null, action, resourceType, resourceId = null, requestId }) {
  try {
    await AuditLog.create({
      userId,
      action,
      resourceType,
      resourceId: resourceId ? String(resourceId) : null,
      requestId: requestId || "system",
    });
  } catch (err) {
    logger.warn("Audit log write failed", { action, error: err.message });
  }
}
