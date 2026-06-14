import { z } from "zod";

export const loginSchema = z.object({
  id: z.string().min(3, "User ID or Email is required"),
  password: z.string().min(6, "Password must be at least 6 characters"),
  rememberMe: z.boolean().optional(),
});

export type LoginFormValues = z.infer<typeof loginSchema>;

export const registerSchema = z.object({
  // Section 1: Account Information
  fullName: z.string().min(2, "Full name is required"),
  username: z.string().min(3, "Username must be at least 3 characters"),
  email: z.string().email("Invalid email address"),
  password: z.string().min(8, "Password must be at least 8 characters"),
  confirmPassword: z.string()
}).refine((data) => data.password === data.confirmPassword, {
  message: "Passwords do not match",
  path: ["confirmPassword"],
});

export const locationSchema = z.object({
  // Section 2: Location Information
  country: z.string().min(2, "Country is required"),
  state: z.string().min(2, "State is required"),
  district: z.string().min(2, "District is required"),
  city: z.string().min(2, "City / Village is required"),
  pincode: z.string().min(5, "Valid pincode is required"),
  latitude: z.number().optional(),
  longitude: z.number().optional(),
});

export const emergencySchema = z.object({
  // Section 3: Emergency Information
  emergencyContactName: z.string().min(2, "Emergency contact name is required"),
  emergencyContactNumber: z.string().min(10, "Valid phone number is required"),
  relationship: z.string().min(2, "Relationship is required"),
});

export const disasterProfileSchema = z.object({
  // Section 4: Disaster Profile (array of strings)
  disasters: z.array(z.string()).min(1, "Select at least one relevant disaster"),
});

export const specialAssistanceSchema = z.object({
  // Section 5: Special Assistance Profile (array of strings)
  assistanceGroups: z.array(z.string()).min(1, "Select at least one option, or 'None'"),
});

export const safetyPreferencesSchema = z.object({
  // Section 6: Safety Preferences
  alertMethod: z.enum(["In-App Notifications", "Email Notifications", "Both"], {
    errorMap: () => ({ message: "Please select a preferred alert method" }),
  }),
  evacuationPreference: z.enum(["Nearest Shelter", "Nearest Hospital", "Fastest Safe Route"], {
    errorMap: () => ({ message: "Please select an evacuation preference" }),
  }),
});

// Full unified schema if needed, but we'll use step-by-step validation
export const fullRegistrationSchema = z.object({
  ...registerSchema.shape,
  ...locationSchema.shape,
  ...emergencySchema.shape,
  ...disasterProfileSchema.shape,
  ...specialAssistanceSchema.shape,
  ...safetyPreferencesSchema.shape,
});

export type RegisterFormValues = z.infer<typeof registerSchema>;
export type LocationFormValues = z.infer<typeof locationSchema>;
export type EmergencyFormValues = z.infer<typeof emergencySchema>;
export type DisasterProfileFormValues = z.infer<typeof disasterProfileSchema>;
export type SpecialAssistanceFormValues = z.infer<typeof specialAssistanceSchema>;
export type SafetyPreferencesFormValues = z.infer<typeof safetyPreferencesSchema>;
export type FullRegistrationFormValues = z.infer<typeof fullRegistrationSchema>;
