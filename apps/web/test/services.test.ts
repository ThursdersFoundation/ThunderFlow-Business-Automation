import { beforeEach, describe, expect, it, vi } from "vitest";

import { ApiError, request } from "@/services/api";
import * as authService from "@/services/auth.service";
import type { TokenPair } from "@/types/auth";
import type { User } from "@/types/user";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

const TOKENS: TokenPair = {
  access_token: "new-access",
  refresh_token: "new-refresh",
  token_type: "bearer",
  expires_in: 1800,
};

const USER: User = {
  id: 7,
  email: "volt@thunderflow.io",
  full_name: "Reed Volt",
  role: "manager",
  is_active: true,
  avatar_url: null,
  last_login_at: null,
  created_at: new Date().toISOString(),
};

describe("api client", () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it("attaches the stored bearer token", async () => {
    window.localStorage.setItem("thunderflow.access-token", JSON.stringify("token-1"));
    const fetchSpy = vi.spyOn(global, "fetch").mockResolvedValue(jsonResponse({ ok: true }));

    await request("/users/me");
    const [, init] = fetchSpy.mock.calls[0] as [string, RequestInit];
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer token-1");
  });

  it("surfaces backend error envelopes as ApiError", async () => {
    vi.spyOn(global, "fetch").mockResolvedValue(
      jsonResponse({ error: { code: "NOT_FOUND", message: "Missing" } }, 404),
    );
    const error = await request("/missing").catch((err: ApiError) => err);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.code).toBe("NOT_FOUND");
    expect(error.status).toBe(404);
  });

  it("refreshes once on 401 then retries", async () => {
    window.localStorage.setItem("thunderflow.refresh-token", JSON.stringify("refresh-1"));
    const fetchSpy = vi
      .spyOn(global, "fetch")
      // 1st call: original request → 401
      .mockResolvedValueOnce(jsonResponse({ error: { code: "AUTHENTICATION_FAILED", message: "expired" } }, 401))
      // 2nd call: refresh endpoint → new tokens
      .mockResolvedValueOnce(jsonResponse(TOKENS))
      // 3rd call: retried request → success
      .mockResolvedValueOnce(jsonResponse(USER));

    const user = await request<User>("/auth/me");
    expect(user.id).toBe(7);
    expect(fetchSpy).toHaveBeenCalledTimes(3);
    expect(window.localStorage.getItem("thunderflow.access-token")).toBe(JSON.stringify("new-access"));
  });
});

describe("auth.service", () => {
  beforeEach(() => {
    window.localStorage.clear();
    vi.restoreAllMocks();
  });

  it("login persists tokens and the user", async () => {
    const fetchSpy = vi
      .spyOn(global, "fetch")
      .mockResolvedValueOnce(jsonResponse(TOKENS))
      .mockResolvedValueOnce(jsonResponse(USER));

    const user = await authService.login({ email: "volt@thunderflow.io", password: "pw" });
    expect(user.email).toBe("volt@thunderflow.io");
    expect(fetchSpy).toHaveBeenCalledTimes(2);
    expect(window.localStorage.getItem("thunderflow.refresh-token")).toBe(JSON.stringify("new-refresh"));
  });

  it("logout wipes local credentials", async () => {
    window.localStorage.setItem("thunderflow.access-token", JSON.stringify("a"));
    window.localStorage.setItem("thunderflow.refresh-token", JSON.stringify("r"));
    vi.spyOn(global, "fetch").mockResolvedValue(jsonResponse({ message: "Logged out" }));

    await authService.logout();
    expect(window.localStorage.getItem("thunderflow.access-token")).toBeNull();
    expect(window.localStorage.getItem("thunderflow.refresh-token")).toBeNull();
  });
});
