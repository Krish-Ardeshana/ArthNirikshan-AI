import dotenv from "dotenv";

dotenv.config();

export const env = {
  port: Number(process.env.PORT || 5000),
  nodeEnv: process.env.NODE_ENV || "development",
  mongodbUri: process.env.MONGODB_URI || "",
  jwtSecret: process.env.JWT_SECRET || "",
  jwtExpiresIn: process.env.JWT_EXPIRES_IN || "1d",
  mlServiceUrl: (process.env.ML_SERVICE_URL || "http://127.0.0.1:8000").replace(/\/$/, ""),
  mlServiceSecret: process.env.ML_SERVICE_SECRET || "",
  frontendUrl: process.env.FRONTEND_URL || "http://localhost:5173",
  mlRequestTimeoutMs: Number(process.env.ML_REQUEST_TIMEOUT_MS || 15000),
};
