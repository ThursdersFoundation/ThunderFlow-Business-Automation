/**
 * Typed fetch client for the ThunderFlow API.
 * - Attaches the stored access token
 * - On a 401 it attempts ONE token refresh then retries the request
 * - Normalises backend errors into `ApiError`
 */

import { env } from "@/lib/env";
import { logger } from "@/lib/logger";
import { STORAGE_KEYS } from "@/lib/constants";
import * as storage from "@/lib/storage";
import type { TokenPair } from "@/types/auth";
import type { ApiErrorBody } from "@/types/api";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details?: unknown;

  constructor(status: number, code: string, message: string, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }

  get isAuthError(): boolean {
    return this.status === 401;
  }
}

interface RequestOptions {
  method?: "GET" | "POST" | "PUT" | "PATCH" | "DELETE";
  body?: unknown;
  query?: Record<string, string | number | boolean | undefined>;
  auth?: boolean;
  skipRefreshRetry?: boolean;
  headers?: Record<string, string>;
}

function buildUrl(path: string, query?: RequestOptions["query"]): string {
  const url = new URL(`${env.apiUrl.replace(/\/$/, "")}${path}`);
  if (query) {
    for (const [key, value] of Object.entries(query)) {
      if (value !== undefined) url.searchParams.set(key, String(value));
    }
  }
  return url.toString();
}

async function parseBody<T>(response: Response): Promise<T> {
  if (response.status === 204) return undefined as T;
  const text = await response.text();
  if (!text) return undefined as T;
  try {
    return JSON.parse(text) as T;
  } catch {
    throw new ApiError(response.status, "BAD_RESPONSE", "API returned a non-JSON response");
  }
}

async function toApiError(response: Response): Promise<ApiError> {
  try {
    const body = (await response.json()) as ApiErrorBody;
    if (body?.error) {
      return new ApiError(response.status, body.error.code, body.error.message, body.error.details);
    }
  } catch {
    /* fall through */
  }
  return new ApiError(response.status, "HTTP_ERROR", response.statusText || "Request failed");
}

async function refreshTokens(): Promise<boolean> {
  const refresh_token = storage.readString(STORAGE_KEYS.refreshToken);
  if (!refresh_token) return false;
  try {
    const response = await fetch(buildUrl("/auth/refresh"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token }),
    });
    if (!response.ok) return false;
    const tokens = (await response.json()) as TokenPair;
    storage.writeString(STORAGE_KEYS.accessToken, tokens.access_token);
    storage.writeString(STORAGE_KEYS.refreshToken, tokens.refresh_token);
    return true;
  } catch (error) {
    logger.warn("Token refresh failed", error);
    return false;
  }
}

export async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = "GET", body, query, auth = true, skipRefreshRetry = false, headers } = options;

  const requestHeaders: Record<string, string> = { Accept: "application/json", ...headers };
  if (body !== undefined) requestHeaders["Content-Type"] = "application/json";
  if (auth) {
    const token = storage.readString(STORAGE_KEYS.accessToken);
    if (token) requestHeaders.Authorization = `Bearer ${token}`;
  }

  let response: Response;
  try {
    response = await fetch(buildUrl(path, query), {
      method,
      headers: requestHeaders,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch (error) {
    throw new ApiError(0, "NETWORK_ERROR", "Cannot reach the ThunderFlow API", error);
  }

  if (response.status === 401 && auth && !skipRefreshRetry) {
    const refreshed = await refreshTokens();
    if (refreshed) {
      return request<T>(path, { ...options, skipRefreshRetry: true });
    }
    storage.remove(STORAGE_KEYS.accessToken);
    storage.remove(STORAGE_KEYS.refreshToken);
  }

  if (!response.ok) throw await toApiError(response);
  return parseBody<T>(response);
}

export const api = { request, ApiError };
