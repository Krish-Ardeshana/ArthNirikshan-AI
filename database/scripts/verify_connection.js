import dotenv from "dotenv";
import mongoose from "mongoose";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
dotenv.config({ path: path.resolve(__dirname, "../../backend/node-api/.env") });

async function verifyConnection() {
  const uri = process.env.MONGODB_URI;
  if (!uri) {
    console.error("MONGODB_URI is not set. Configure backend/node-api/.env or environment variable.");
    process.exit(1);
  }

  await mongoose.connect(uri, { serverSelectionTimeoutMS: 8000 });
  const ping = await mongoose.connection.db.admin().ping();
  console.log("MongoDB Atlas connection verified:", ping);
  await mongoose.disconnect();
}

verifyConnection().catch((err) => {
  console.error("MongoDB Atlas connection failed:", err.message);
  process.exit(1);
});
