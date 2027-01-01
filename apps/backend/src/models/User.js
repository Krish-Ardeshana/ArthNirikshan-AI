import mongoose from "mongoose";

const userSchema = new mongoose.Schema(
  {
    name: { type: String, required: true, trim: true, minlength: 2, maxlength: 100 },
    email: { type: String, required: true, unique: true, lowercase: true, trim: true },
    passwordHash: { type: String, required: true },
    role: { type: String, enum: ["analyst", "admin"], default: "analyst" },
    isActive: { type: Boolean, default: true },
    resetTokenHash: { type: String, default: null },
    resetTokenExpiresAt: { type: Date, default: null },
    preferences: {
      defaultCurrency: { type: String, default: "INR" },
      emailAlerts: { type: Boolean, default: true },
    },
  },
  { timestamps: true }
);

userSchema.set("toJSON", { virtuals: true });

export const User = mongoose.model("User", userSchema);
