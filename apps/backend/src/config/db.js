import mongoose from "mongoose";
import { env } from "./env.js";
import { logger } from "../utils/logger.js";

export async function connectDatabase() {
  if (!env.mongodbUri) {
    throw new Error("MONGODB_URI environment variable is required.");
  }
  await mongoose.connect(env.mongodbUri, {
    maxPoolSize: 20,
    serverSelectionTimeoutMS: 8000,
  });
  logger.info("Connected to MongoDB Atlas.");
}
