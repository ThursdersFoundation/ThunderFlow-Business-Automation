import { beforeEach, describe, expect, it, vi } from "vitest";

import { authService } from "@/features/auth";
import * as authBase from "@/services/auth.service";
import type { User } from "@/types/user";

const DEMO_USER: User = {
  id: 1,
  email: "ada@thunderflow.io",
  full_name: "Ada Storm",
  role: "admin",
  is_active: true,
  avatar_url: null,
  last_login_at: null,
  created_at: new Date().toISOString(),
};

describe("auth feature", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("login delegates to the service with a payload", async () => {
    const spy = vi.spyOn(authBase, "login").mockResolvedValue(DEMO_USER);
    const user = await authService.login("ada@thunderflow.io", "Volt!1234");
    expect(spy).toHaveBeenCalledWith({ email: "ada@thunderflow.io", password: "Volt!1234" });
    expect(user.full_name).toBe("Ada Storm");
  });

  it("register delegates to the service", async () => {
    const spy = vi.spyOn(authBase, "register").mockResolvedValue(DEMO_USER);
    await authService.register("ada@thunderflow.io", "Volt!1234", "Ada Storm");
    expect(spy).toHaveBeenCalledWith({ email: "ada@thunderflow.io", password: "Volt!1234", full_name: "Ada Storm" });
  });

  it("logout clears stored identity", async () => {
    vi.spyOn(authBase, "logout").mockResolvedValue(undefined);
    await authService.logout();
    expect(authBase.getStoredUser()).toBeNull();
  });

  it("isAuthenticated reflects token presence", () => {
    vi.spyOn(authBase, "isAuthenticated").mockReturnValue(true);
    expect(authService.isAuthenticated()).toBe(true);
  });
});
