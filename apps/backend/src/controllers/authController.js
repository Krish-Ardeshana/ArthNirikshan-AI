import crypto from "crypto";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import { env } from "../config/env.js";
import { User } from "../models/User.js";
import { recordAuditLog } from "../services/auditService.js";
import { validateLoginInput, validateRegisterInput } from "../validators/authValidator.js";

function signJwt(user) {
  if (!env.jwtSecret) {
    const err = new Error("JWT_SECRET is not configured.");
    err.statusCode = 503;
    throw err;
  }
  return jwt.sign({ sub: String(user._id), role: user.role }, env.jwtSecret, {
    expiresIn: env.jwtExpiresIn,
  });
}

function sanitizeUser(user) {
  return {
    id: String(user._id),
    name: user.name,
    email: user.email,
    role: user.role,
    isActive: user.isActive,
    preferences: user.preferences,
    createdAt: user.createdAt,
  };
}

export async function register(req, res, next) {
  try {
    const { error, data } = validateRegisterInput(req.body);
    if (error) return res.status(400).json({ success: false, message: error });

    const existing = await User.findOne({ email: data.email });
    if (existing) {
      return res.status(409).json({ success: false, message: "An account with this email already exists." });
    }

    const passwordHash = await bcrypt.hash(data.password, 12);
    const user = await User.create({
      name: data.name,
      email: data.email,
      passwordHash,
      role: "analyst",
    });

    const token = signJwt(user);
    await recordAuditLog({
      userId: user._id,
      action: "USER_REGISTERED",
      resourceType: "user",
      resourceId: user._id,
      requestId: req.requestId,
    });

    return res.status(201).json({
      success: true,
      token,
      user: sanitizeUser(user),
    });
  } catch (err) {
    return next(err);
  }
}

export async function login(req, res, next) {
  try {
    const { error, data } = validateLoginInput(req.body);
    if (error) return res.status(400).json({ success: false, message: error });

    const user = await User.findOne({ email: data.email });
    if (!user || !user.isActive) {
      return res.status(401).json({ success: false, message: "Invalid email or password." });
    }

    const passwordMatch = await bcrypt.compare(data.password, user.passwordHash);
    if (!passwordMatch) {
      return res.status(401).json({ success: false, message: "Invalid email or password." });
    }

    const token = signJwt(user);
    await recordAuditLog({
      userId: user._id,
      action: "USER_LOGIN",
      resourceType: "user",
      resourceId: user._id,
      requestId: req.requestId,
    });

    return res.json({
      success: true,
      token,
      user: sanitizeUser(user),
    });
  } catch (err) {
    return next(err);
  }
}

export async function logout(req, res) {
  res.clearCookie("auth_token");
  if (req.user) {
    await recordAuditLog({
      userId: req.user._id,
      action: "USER_LOGOUT",
      resourceType: "user",
      resourceId: req.user._id,
      requestId: req.requestId,
    });
  }
  return res.json({ success: true, message: "Logged out successfully." });
}

export async function getMe(req, res) {
  return res.json({ success: true, user: sanitizeUser(req.user) });
}

export async function forgotPassword(req, res, next) {
  try {
    const email = typeof req.body?.email === "string" ? req.body.email.trim().toLowerCase() : "";
    if (!email) {
      return res.status(400).json({ success: false, message: "Email is required." });
    }
    const user = await User.findOne({ email });
    if (user) {
      const rawToken = crypto.randomBytes(24).toString("hex");
      user.resetTokenHash = crypto.createHash("sha256").update(rawToken).digest("hex");
      user.resetTokenExpiresAt = new Date(Date.now() + 30 * 60 * 1000);
      await user.save();

      await recordAuditLog({
        userId: user._id,
        action: "PASSWORD_RESET_REQUESTED",
        resourceType: "user",
        resourceId: user._id,
        requestId: req.requestId,
      });

      // In production, send via email provider; never leak in prod response
      if (env.nodeEnv !== "production") {
        return res.json({
          success: true,
          message: "If an account exists, a reset token has been generated.",
          devResetToken: rawToken,
        });
      }
    }
    return res.json({
      success: true,
      message: "If an account exists, a password reset instruction has been sent.",
    });
  } catch (err) {
    return next(err);
  }
}

export async function resetPassword(req, res, next) {
  try {
    const token = typeof req.body?.token === "string" ? req.body.token.trim() : "";
    const newPassword = typeof req.body?.newPassword === "string" ? req.body.newPassword : "";
    if (!token || newPassword.length < 8 || newPassword.length > 128) {
      return res.status(400).json({
        success: false,
        message: "Valid reset token and new password (8-128 chars) are required.",
      });
    }

    const tokenHash = crypto.createHash("sha256").update(token).digest("hex");
    const user = await User.findOne({
      resetTokenHash: tokenHash,
      resetTokenExpiresAt: { $gt: new Date() },
    });

    if (!user) {
      return res.status(400).json({ success: false, message: "Invalid or expired reset token." });
    }

    user.passwordHash = await bcrypt.hash(newPassword, 12);
    user.resetTokenHash = null;
    user.resetTokenExpiresAt = null;
    await user.save();

    await recordAuditLog({
      userId: user._id,
      action: "PASSWORD_RESET_COMPLETED",
      resourceType: "user",
      resourceId: user._id,
      requestId: req.requestId,
    });

    return res.json({ success: true, message: "Password has been reset successfully." });
  } catch (err) {
    return next(err);
  }
}

export async function changePassword(req, res, next) {
  try {
    const currentPassword = typeof req.body?.currentPassword === "string" ? req.body.currentPassword : "";
    const newPassword = typeof req.body?.newPassword === "string" ? req.body.newPassword : "";
    if (!currentPassword || newPassword.length < 8 || newPassword.length > 128) {
      return res.status(400).json({
        success: false,
        message: "Current password and new password (8-128 chars) are required.",
      });
    }

    const user = await User.findById(req.user._id);
    const matches = await bcrypt.compare(currentPassword, user.passwordHash);
    if (!matches) {
      return res.status(401).json({ success: false, message: "Current password is incorrect." });
    }

    user.passwordHash = await bcrypt.hash(newPassword, 12);
    await user.save();

    await recordAuditLog({
      userId: user._id,
      action: "PASSWORD_CHANGED",
      resourceType: "user",
      resourceId: user._id,
      requestId: req.requestId,
    });

    return res.json({ success: true, message: "Password updated successfully." });
  } catch (err) {
    return next(err);
  }
}
