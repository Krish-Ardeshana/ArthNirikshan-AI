import dotenv from "dotenv";

dotenv.config();

const frontendOrigins = (process.env.FRONTEND_URL || "http://localhost:5173")
  .split(",")
  .map((o) => o.trim())
  .filter(Boolean);

export const env = {
  port: Number(process.env.PORT || 5000),
  nodeEnv: process.env.NODE_ENV || "development",
  mongodbUri: process.env.MONGODB_URI || "",
  jwtSecret: process.env.JWT_SECRET || "",
  jwtExpiresIn: process.env.JWT_EXPIRES_IN || "1d",
  mlServiceUrl: (process.env.ML_SERVICE_URL || "http://127.0.0.1:8000").replace(/\/$/, ""),
  mlServiceSecret: process.env.ML_SERVICE_SECRET || "",
  frontendUrl: frontendOrigins.length === 1 ? frontendOrigins[0] : frontendOrigins,
  mlRequestTimeoutMs: Number(process.env.ML_REQUEST_TIMEOUT_MS || 15000),
};

export function validateRequiredEnv(targetEnv = env) {
  const missing = [];
  if (!targetEnv.mongodbUri) missing.push("MONGODB_URI");
  if (!targetEnv.jwtSecret) missing.push("JWT_SECRET");
  if (!targetEnv.mlServiceSecret) missing.push("ML_SERVICE_SECRET");
  if (targetEnv.nodeEnv === "production" && !process.env.FRONTEND_URL) {
    missing.push("FRONTEND_URL");
  }
  if (missing.length > 0) {
    throw new Error(`Missing required environment variable(s): ${missing.join(", ")}`);
  }
}
