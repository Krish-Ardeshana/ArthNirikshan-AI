import mongoose from "mongoose";

const applicantSchema = new mongoose.Schema(
  {
    userId: { type: mongoose.Schema.Types.ObjectId, ref: "User", required: true, index: true },
    applicantReference: { type: String, required: true, trim: true, maxlength: 64 },
    applicantProfile: {
      ageYears: { type: Number, required: true, min: 18, max: 100 },
      codeGender: { type: String, required: true, enum: ["M", "F", "XNA"] },
      nameEducationType: { type: String, required: true },
    },
    employmentDetails: {
      isEmployed: { type: Boolean, required: true },
      employmentYears: { type: Number, default: 0, min: 0, max: 70 },
      nameIncomeType: { type: String, required: true },
      occupationType: { type: String, default: null },
    },
    financialDetails: {
      amtIncomeTotal: { type: Number, required: true, min: 1 },
      amtCredit: { type: Number, required: true, min: 1 },
      amtAnnuity: { type: Number, required: true, min: 1 },
      amtGoodsPrice: { type: Number, default: null },
      nameContractType: { type: String, required: true },
      extSource1: { type: Number, default: null, min: 0, max: 1 },
      extSource2: { type: Number, default: null, min: 0, max: 1 },
      extSource3: { type: Number, default: null, min: 0, max: 1 },
    },
    householdDetails: {
      nameFamilyStatus: { type: String, required: true },
      cntChildren: { type: Number, default: 0, min: 0, max: 20 },
      cntFamMembers: { type: Number, default: 1, min: 1, max: 25 },
      flagOwnCar: { type: String, enum: ["Y", "N"], default: "N" },
      ownCarAge: { type: Number, default: null, min: 0, max: 80 },
      flagOwnRealty: { type: String, enum: ["Y", "N"], default: "Y" },
      nameHousingType: { type: String, required: true },
    },
  },
  { timestamps: true }
);

applicantSchema.index({ userId: 1, createdAt: -1 });
applicantSchema.index({ userId: 1, applicantReference: 1 });

export const Applicant = mongoose.model("Applicant", applicantSchema);
