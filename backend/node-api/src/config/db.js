import mongoose from "mongoose";
import { env } from "./env.js";
import { logger } from "../utils/logger.js";

export async function connectDatabase() {
  if (!env.mongodbUri) {
    throw new Error("MONGODB_URI environment variable is required.");
  }
  try {
    await mongoose.connect(env.mongodbUri, {
      maxPoolSize: 20,
      serverSelectionTimeoutMS: 8000,
    });
    logger.info("Connected to MongoDB Atlas.");
  } catch (err) {
    // Sanitize error to prevent connection string or credential leakage
    const safeMsg = String(err.message || "Connection failed").replace(/mongodb(\+srv)?:\/\/[^@]+@/gi, "mongodb$1://<redacted>@");
    throw new Error(`MongoDB Atlas connection error: ${safeMsg}`);
  }
}
