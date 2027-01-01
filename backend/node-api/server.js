import mongoose from "mongoose";
import { createApp } from "./src/app.js";
import { connectDatabase } from "./src/config/db.js";
import { env, validateRequiredEnv } from "./src/config/env.js";
import { logger } from "./src/utils/logger.js";

async function startServer() {
  try {
    validateRequiredEnv();
    await connectDatabase();
    const app = createApp();
    const server = app.listen(env.port, () => {
      logger.info(`ArthNirikshan AI Backend listening on port ${env.port} (${env.nodeEnv})`);
    });

    const shutdown = async (signal) => {
      logger.info(`Received ${signal}, shutting down gracefully...`);
      server.close(async () => {
        await mongoose.connection.close();
        process.exit(0);
      });
    };
    process.on("SIGINT", () => shutdown("SIGINT"));
    process.on("SIGTERM", () => shutdown("SIGTERM"));
  } catch (err) {
    logger.error("Failed to start backend server", { error: err.message });
    process.exit(1);
  }
}

startServer();
