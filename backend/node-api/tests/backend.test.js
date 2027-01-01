import assert from "node:assert/strict";
import test from "node:test";
import bcrypt from "bcryptjs";
import jwt from "jsonwebtoken";
import request from "supertest";

process.env.JWT_SECRET = "test-jwt-secret-for-unit-tests";
process.env.ML_SERVICE_SECRET = "test-ml-secret";

const { createApp } = await import("../src/app.js");
const { Assessment } = await import("../src/models/Assessment.js");
const { AuditLog } = await import("../src/models/AuditLog.js");
const { User } = await import("../src/models/User.js");

const app = createApp();

test("Health endpoint returns 200", async () => {
  const res = await request(app).get("/health");
  assert.equal(res.status, 200);
  assert.equal(res.body.status, "healthy");
});

test("Protected route rejects missing JWT with 401", async () => {
  const res = await request(app).get("/api/assessments");
  assert.equal(res.status, 401);
});

test("Register, Login, Invalid credentials, and Ownership enforcement", async () => {
  const fakeUsers = [];
  const origFindOne = User.findOne;
  const origCreate = User.create;
  const origFindById = User.findById;
  const origAuditCreate = AuditLog.create;

  AuditLog.create = async () => ({});
  User.findOne = async (query) => fakeUsers.find((u) => u.email === query.email) || null;
  User.create = async (doc) => {
    const created = { _id: `user_${fakeUsers.length + 1}`, ...doc, isActive: true, createdAt: new Date() };
    fakeUsers.push(created);
    return created;
  };
  User.findById = (id) => ({
    select: async () => fakeUsers.find((u) => u._id === id) || null,
  });

  try {
    // 1. Register
    const reg = await request(app).post("/api/auth/register").send({
      name: "Krish Analyst",
      email: "krish@example.com",
      password: "Password123!",
    });
    assert.equal(reg.status, 201);
    assert.ok(reg.body.token);
    assert.equal(reg.body.user.passwordHash, undefined);

    // 2. Invalid credentials
    const badLogin = await request(app).post("/api/auth/login").send({
      email: "krish@example.com",
      password: "WrongPassword!",
    });
    assert.equal(badLogin.status, 401);

    // 3. Valid login
    const goodLogin = await request(app).post("/api/auth/login").send({
      email: "krish@example.com",
      password: "Password123!",
    });
    assert.equal(goodLogin.status, 200);
    assert.ok(goodLogin.body.token);

    // 4. Protected /me works with JWT
    const me = await request(app)
      .get("/api/auth/me")
      .set("Authorization", `Bearer ${goodLogin.body.token}`);
    assert.equal(me.status, 200);
    assert.equal(me.body.user.email, "krish@example.com");

    // 5. Invalid assessment input returns 400
    const badAsm = await request(app)
      .post("/api/assessments")
      .set("Authorization", `Bearer ${goodLogin.body.token}`)
      .send({ age_years: 12, code_gender: "M", amt_income_total: -10, amt_credit: 1000, amt_annuity: 100 });
    assert.equal(badAsm.status, 400);

    // 6. Ownership check on GET /api/assessments/:id
    const origAsmFindOne = Assessment.findOne;
    Assessment.findOne = (q) => ({
      lean: async () => (q.userId === "user_1" && q._id === "asm_1" ? { _id: "asm_1", userId: "user_1" } : null),
    });

    const otherToken = jwt.sign({ sub: "user_2", role: "analyst" }, process.env.JWT_SECRET);
    const user2 = { _id: "user_2", name: "Other", email: "other@example.com", isActive: true, role: "analyst" };
    fakeUsers.push(user2);

    const forbiddenRead = await request(app)
      .get("/api/assessments/asm_1")
      .set("Authorization", `Bearer ${otherToken}`);
    assert.equal(forbiddenRead.status, 404);

    Assessment.findOne = origAsmFindOne;
  } finally {
    User.findOne = origFindOne;
    User.create = origCreate;
    User.findById = origFindById;
    AuditLog.create = origAuditCreate;
  }
});

test("Security: Analytics, Monitoring, Export, and Oversized Payload enforcement", async () => {
  const unauthOverview = await request(app).get("/api/analytics/overview");
  assert.equal(unauthOverview.status, 401);

  const unauthExport = await request(app).get("/api/analytics/export");
  assert.equal(unauthExport.status, 401);

  const unauthMonitoring = await request(app).get("/api/monitoring/summary");
  assert.equal(unauthMonitoring.status, 401);

  const invalidJwt = await request(app)
    .get("/api/analytics/overview")
    .set("Authorization", "Bearer invalid.jwt.token");
  assert.equal(invalidJwt.status, 401);

  const expiredToken = jwt.sign({ sub: "user_1", role: "analyst" }, process.env.JWT_SECRET, { expiresIn: "-10s" });
  const expiredRes = await request(app)
    .get("/api/analytics/overview")
    .set("Authorization", `Bearer ${expiredToken}`);
  assert.equal(expiredRes.status, 401);

  // Oversized JSON payload (>256kb) must be rejected with 413
  const bigBody = { data: "x".repeat(300 * 1024) };
  const bigRes = await request(app).post("/api/auth/login").send(bigBody);
  assert.equal(bigRes.status, 413);
});

test("Environment validation throws when required variables are missing", async () => {
  const { validateRequiredEnv } = await import("../src/config/env.js");
  assert.throws(
    () => validateRequiredEnv({ mongodbUri: "", jwtSecret: "", mlServiceSecret: "", nodeEnv: "development" }),
    /Missing required environment variable/
  );
});
