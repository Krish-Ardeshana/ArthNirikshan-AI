import cookieParser from "cookie-parser";
import cors from "cors";
import express from "express";
import helmet from "helmet";
import mongoose from "mongoose";
import axios from "axios";
import { env } from "./config/env.js";
import { attachRequestId, errorHandler, notFoundHandler } from "./middleware/errorHandler.js";
import { apiRateLimiter } from "./middleware/rateLimiter.js";
import analyticsRoutes from "./routes/analyticsRoutes.js";
import assessmentRoutes from "./routes/assessmentRoutes.js";
import authRoutes from "./routes/authRoutes.js";

export function createApp() {
  const app = express();

  app.set("trust proxy", 1);
  app.use(attachRequestId);
  app.use(helmet());
  app.use(
    cors({
      origin: env.frontendUrl,
      credentials: true,
    })
  );
  app.use(express.json({ limit: "256kb" }));
  app.use(cookieParser());
  app.use("/api", apiRateLimiter);

  app.get("/health", (_req, res) => {
    res.json({ status: "healthy", service: "arthnirikshan-backend", timestamp: new Date().toISOString() });
  });

  app.get("/api/health", (_req, res) => {
    res.json({ status: "healthy", service: "arthnirikshan-backend", timestamp: new Date().toISOString() });
  });

  app.get("/api/health/ready", async (_req, res) => {
    const dbReady = mongoose.connection.readyState === 1;
    let mlReady = false;
    try {
      const mlRes = await axios.get(`${env.mlServiceUrl}/health`, { timeout: 2500 });
      mlReady = Boolean(mlRes.data?.model_loaded);
    } catch {
      mlReady = false;
    }
    const ready = dbReady && mlReady;
    res.status(ready ? 200 : 503).json({
      status: ready ? "ready" : "degraded",
      dependencies: { database: dbReady ? "connected" : "disconnected", mlService: mlReady ? "ready" : "unavailable" },
    });
  });

  app.use("/api/auth", authRoutes);
  app.use("/api", assessmentRoutes);
  app.use("/api", analyticsRoutes);

  app.use(notFoundHandler);
  app.use(errorHandler);

  return app;
}
