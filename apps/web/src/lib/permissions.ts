/**
 * Frontend permission mirror of the backend matrix (app/core/permissions.py).
 * Used for UI gating only — the API remains the source of truth.
 */

import type { Role } from "@/types/user";

const FULL_ACCESS = ["*"];

export const ROLE_PERMISSIONS: Record<Role, string[]> = {
  admin: FULL_ACCESS,
  manager: [
    "users:read",
    "projects:*",
    "dashboard:*",
    "notifications:*",
    "analytics:*",
    "settings:read",
  ],
  member: [
    "projects:read",
    "projects:write",
    "dashboard:read",
    "notifications:read",
    "analytics:read",
    "settings:read",
  ],
  viewer: ["projects:read", "dashboard:read", "notifications:read", "settings:read"],
};

function hasPermission(role: Role, permission: string): boolean {
  const granted = ROLE_PERMISSIONS[role] ?? [];
  if (granted.includes("*") || granted.includes(permission)) return true;
  const resource = permission.split(":", 1)[0];
  return granted.includes(`${resource}:*`);
}

export function can(role: Role | undefined | null, permission: string): boolean {
  if (!role) return false;
  return hasPermission(role, permission);
}

export function canAny(role: Role | undefined | null, permissions: string[]): boolean {
  return permissions.some((permission) => can(role, permission));
}
