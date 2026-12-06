import { describe, expect, it, vi } from "vitest";

import { loadDashboard } from "@/features/dashboard";
import { canTransition, loadProjects, nextActions } from "@/features/projects";
import { loadAnalytics } from "@/features/analytics";
import { can } from "@/lib/permissions";
import type { Project } from "@/types/project";

const demoProject: Project = {
  id: 1,
  name: "Demo",
  code: "DEMO01",
  description: null,
  status: "active",
  priority: "high",
  progress: 50,
  owner_id: 1,
  budget: null,
  start_date: null,
  due_date: null,
  completed_at: null,
  owner_name: null,
  member_ids: [],
  member_count: 0,
  is_overdue: false,
  created_at: new Date().toISOString(),
};

describe("features/dashboard", () => {
  it("falls back to demo data when the API is unreachable", async () => {
    vi.spyOn(global, "fetch").mockRejectedValue(new TypeError("network down"));
    const view = await loadDashboard();
    expect(view.demo).toBe(true);
    expect(view.summary.total_projects).toBeGreaterThan(0);
    expect(view.activity.length).toBeGreaterThan(0);
  });
});

describe("features/projects", () => {
  it("falls back to demo projects when offline", async () => {
    vi.spyOn(global, "fetch").mockRejectedValue(new TypeError("network down"));
    const view = await loadProjects();
    expect(view.demo).toBe(true);
    expect(view.items.length).toBeGreaterThan(0);
  });

  it("validates lifecycle transitions against the backend map", () => {
    expect(canTransition("draft", "pending_approval")).toBe(true);
    expect(canTransition("draft", "active")).toBe(false);
    expect(canTransition("active", "completed")).toBe(true);
    expect(canTransition("completed", "active")).toBe(false);
    expect(nextActions("archived")).toEqual([]);
  });

  it("returns real data when the API responds", async () => {
    vi.spyOn(global, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({ items: [demoProject], meta: { page: 1, size: 10, total: 1, pages: 1 } }),
        { status: 200, headers: { "Content-Type": "application/json" } },
      ),
    );
    const view = await loadProjects();
    expect(view.demo).toBe(false);
    expect(view.items[0].code).toBe("DEMO01");
  });
});

describe("features/analytics", () => {
  it("falls back to demo analytics offline", async () => {
    vi.spyOn(global, "fetch").mockRejectedValue(new TypeError("network down"));
    const view = await loadAnalytics();
    expect(view.demo).toBe(true);
    expect(view.projects.monthly).toHaveLength(6);
  });
});

describe("lib/permissions", () => {
  it("mirrors the backend role matrix", () => {
    expect(can("admin", "users:write")).toBe(true);
    expect(can("manager", "projects:approve")).toBe(true);
    expect(can("member", "users:write")).toBe(false);
    expect(can("viewer", "analytics:read")).toBe(false);
    expect(can(undefined, "dashboard:read")).toBe(false);
  });
});
