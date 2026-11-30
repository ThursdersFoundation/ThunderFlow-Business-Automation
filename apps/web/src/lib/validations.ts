/** Tiny validation helpers used by forms (zero-dependency). */

export interface ValidationResult {
  valid: boolean;
  message?: string;
}

export function required(value: string | undefined | null, label = "This field"): ValidationResult {
  const valid = value !== undefined && value !== null && value.trim().length > 0;
  return valid ? { valid } : { valid, message: `${label} is required` };
}

export function isEmail(value: string): boolean {
  return /^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$/.test(value.trim());
}

export function validateEmail(value: string): ValidationResult {
  if (!value.trim()) return { valid: false, message: "Email is required" };
  return isEmail(value)
    ? { valid: true }
    : { valid: false, message: "Enter a valid email address" };
}

export function validatePassword(value: string): ValidationResult {
  if (value.length < 8) return { valid: false, message: "At least 8 characters" };
  if (!/\d/.test(value)) return { valid: false, message: "Include at least one digit" };
  if (!/[A-Za-z]/.test(value)) return { valid: false, message: "Include at least one letter" };
  return { valid: true };
}

export function maxLength(value: string, max: number): ValidationResult {
  return value.length <= max
    ? { valid: true }
    : { valid: false, message: `Maximum ${max} characters` };
}

export interface LoginFormErrors {
  email?: string;
  password?: string;
}

export function validateLoginForm(email: string, password: string): LoginFormErrors {
  const errors: LoginFormErrors = {};
  const emailCheck = validateEmail(email);
  if (!emailCheck.valid) errors.email = emailCheck.message;
  const passwordCheck = required(password, "Password");
  if (!passwordCheck.valid) errors.password = passwordCheck.message;
  return errors;
}
