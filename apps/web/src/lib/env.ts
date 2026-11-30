/** Read-time environment accessors (NEXT_PUBLIC_* are inlined at build time). */

const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const APP_NAME = process.env.NEXT_PUBLIC_APP_NAME ?? "ThunderFlow";

export const env = {
  apiUrl: API_URL,
  appName: APP_NAME,
  isProduction: process.env.NODE_ENV === "production",
  isDevelopment: process.env.NODE_ENV === "development",
} as const;
