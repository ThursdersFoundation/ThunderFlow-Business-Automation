/** Authentication service — token persistence + auth endpoints. */

import { API_ROUTES, STORAGE_KEYS } from "@/lib/constants";
import * as storage from "@/lib/storage";
import { request } from "./api";
import type { LoginPayload, RegisterPayload, TokenPair } from "@/types/auth";
import type { MessageResponse } from "@/types/api";
import type { User } from "@/types/user";

function persistTokens(tokens: TokenPair): void {
  storage.writeString(STORAGE_KEYS.accessToken, tokens.access_token);
  storage.writeString(STORAGE_KEYS.refreshToken, tokens.refresh_token);
}

export function persistUser(user: User): void {
  storage.write<User>(STORAGE_KEYS.user, user);
}

export function getStoredUser(): User | null {
  return storage.read<User>(STORAGE_KEYS.user);
}

export async function login(payload: LoginPayload): Promise<User> {
  const tokens = await request<TokenPair>(API_ROUTES.auth.login, {
    method: "POST",
    body: payload,
    auth: false,
  });
  persistTokens(tokens);
  const user = await request<User>(API_ROUTES.auth.me);
  persistUser(user);
  return user;
}

export async function register(payload: RegisterPayload): Promise<User> {
  return request<User>(API_ROUTES.auth.register, { method: "POST", body: payload, auth: false });
}

export async function currentUser(): Promise<User | null> {
  try {
    const user = await request<User>(API_ROUTES.auth.me);
    persistUser(user);
    return user;
  } catch {
    return null;
  }
}

export async function changePassword(current_password: string, new_password: string): Promise<void> {
  await request<MessageResponse>(API_ROUTES.auth.changePassword, {
    method: "POST",
    body: { current_password, new_password },
  });
}

export async function logout(): Promise<void> {
  const refresh_token = storage.readString(STORAGE_KEYS.refreshToken);
  if (refresh_token) {
    try {
      await request<MessageResponse>(API_ROUTES.auth.logout, {
        method: "POST",
        body: { refresh_token },
      });
    } catch {
      /* server session may already be gone — clear locally regardless */
    }
  }
  storage.remove(STORAGE_KEYS.accessToken);
  storage.remove(STORAGE_KEYS.refreshToken);
  storage.remove(STORAGE_KEYS.user);
}

export function isAuthenticated(): boolean {
  return !!storage.readString(STORAGE_KEYS.accessToken);
}
