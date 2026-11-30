/** Barrel export for all ThunderFlow types. */

export type { PageMeta, Paginated, ApiErrorBody, MessageResponse } from "./api";
export type { LoginPayload, RegisterPayload, TokenPair } from "./auth";
export type { Role, User, UserCreatePayload, UserUpdatePayload } from "./user";
export type {
  Project,
  ProjectStatus,
  ProjectPriority,
  ProjectCreatePayload,
  ProjectUpdatePayload,
} from "./project";
export type { DashboardSummary, ActivityItem } from "./dashboard";
export type { Notification, AnnouncementPayload } from "./notification";
export type {
  ProjectAnalytics,
  UserAnalytics,
  TimeSeriesPoint,
  OwnerStat,
} from "./analytics";
export type { Setting, SettingValue, SettingUpdatePayload, SettingsBulkPayload } from "./settings";

export type NotificationType =
  | "info"
  | "success"
  | "warning"
  | "project"
  | "approval"
  | "announcement";
