/** App-wide constants: routes, navigation, status/priority presentation maps. */

export type TabId = "overview" | "projects" | "notifications" | "settings";

export const APP_NAME = "ThunderFlow";
export const APP_TAGLINE = "Business Automation ⚡";

export const API_ROUTES = {
  auth: {
    register: "/auth/register",
    login: "/auth/login",
    refresh: "/auth/refresh",
    logout: "/auth/logout",
    me: "/auth/me",
    changePassword: "/auth/change-password",
  },
  users: "/users",
  projects: "/projects",
  dashboard: {
    summary: "/dashboard/summary",
    activity: "/dashboard/activity",
  },
  notifications: {
    root: "/notifications",
    unreadCount: "/notifications/unread-count",
    readAll: "/notifications/read-all",
    readBulk: "/notifications/read-bulk",
    announcements: "/notifications/announcements",
  },
  analytics: {
    projects: "/analytics/projects",
    users: "/analytics/users",
  },
  settings: "/settings",
} as const;

export interface NavItem {
  id: TabId;
  label: string;
  icon: string;
  href: string;
}

export const NAV_ITEMS: NavItem[] = [
  { id: "overview", label: "Overview", icon: "⚡", href: "/#overview" },
  { id: "projects", label: "Projects", icon: "🗂️", href: "/#projects" },
  { id: "notifications", label: "Notifications", icon: "🔔", href: "/#notifications" },
  { id: "settings", label: "Settings", icon: "⚙️", href: "/#settings" },
];

export const TAB_IDS: TabId[] = ["overview", "projects", "notifications", "settings"];

export const PROJECT_STATUS_META: Record<string, { label: string; tone: string }> = {
  draft: { label: "Draft", tone: "neutral" },
  pending_approval: { label: "Pending approval", tone: "warning" },
  active: { label: "Active", tone: "info" },
  on_hold: { label: "On hold", tone: "muted" },
  completed: { label: "Completed", tone: "success" },
  archived: { label: "Archived", tone: "muted" },
};

export const PROJECT_PRIORITY_META: Record<string, { label: string; tone: string }> = {
  low: { label: "Low", tone: "muted" },
  medium: { label: "Medium", tone: "info" },
  high: { label: "High", tone: "warning" },
  critical: { label: "Critical", tone: "danger" },
};

/** Mirrors the backend lifecycle map (workflows/project_workflow.py). */
export const PROJECT_TRANSITIONS: Record<string, string[]> = {
  draft: ["pending_approval", "archived"],
  pending_approval: ["active", "draft", "archived"],
  active: ["on_hold", "completed", "archived"],
  on_hold: ["active", "archived"],
  completed: ["archived"],
  archived: [],
};

export const STORAGE_KEYS = {
  accessToken: "thunderflow.access-token",
  refreshToken: "thunderflow.refresh-token",
  user: "thunderflow.user",
  theme: "thunderflow.theme",
} as const;

export const NOTIFICATION_POLL_MS = 30_000;
