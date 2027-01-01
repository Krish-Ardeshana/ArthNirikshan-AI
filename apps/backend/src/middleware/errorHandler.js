import crypto from "crypto";
import { env } from "../config/env.js";
import { logger } from "../utils/logger.js";

export function attachRequestId(req, res, next) {
  const reqId = req.headers["x-request-id"] || crypto.randomUUID();
  req.requestId = String(reqId);
  res.setHeader("X-Request-Id", req.requestId);
  next();
}

export function notFoundHandler(req, res) {
  res.status(404).json({
    success: false,
    message: "Resource not found.",
    requestId: req.requestId,
  });
}

export function errorHandler(err, req, res, _next) {
  const statusCode = err.statusCode || 500;
  logger.error("Request error", {
    requestId: req.requestId,
    path: req.originalUrl,
    statusCode,
    error: err.message,
  });

  const safeMessage =
    statusCode >= 500 && env.nodeEnv === "production"
      ? "An internal server error occurred."
      : err.message || "Request failed.";

  res.status(statusCode).json({
    success: false,
    message: safeMessage,
    requestId: req.requestId,
  });
}
