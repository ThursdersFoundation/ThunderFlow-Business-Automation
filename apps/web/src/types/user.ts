/** User types (schemas/user.py). */

export type Role = "admin" | "manager" | "member" | "viewer";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  avatar_url: string | null;
  last_login_at: string | null;
  created_at: string;
}

export interface UserCreatePayload {
  email: string;
  password: string;
  full_name: string;
  role?: Role;
  avatar_url?: string | null;
}

export interface UserUpdatePayload {
  full_name?: string;
  role?: Role;
  is_active?: boolean;
  avatar_url?: string | null;
}
