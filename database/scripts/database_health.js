import dotenv from "dotenv";
import mongoose from "mongoose";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: path.resolve(__dirname, "../../backend/node-api/.env") });

async function checkDatabaseHealth() {
  const uri = process.env.MONGODB_URI;
  if (!uri) {
    console.error("MONGODB_URI is not set.");
    process.exit(1);
  }

  await mongoose.connect(uri, { serverSelectionTimeoutMS: 8000 });
  const collections = await mongoose.connection.db.listCollections().toArray();
  console.log("Database:", mongoose.connection.name);
  console.log("Collections:", collections.map((c) => c.name));
  await mongoose.disconnect();
}

checkDatabaseHealth().catch((err) => {
  console.error("Database health check failed:", err.message);
  process.exit(1);
});
