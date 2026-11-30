/** Analytics service. */

import { API_ROUTES } from "@/lib/constants";
import { request } from "./api";
import type { ProjectAnalytics, UserAnalytics } from "@/types/analytics";

export function getProjectAnalytics(periodDays = 90): Promise<ProjectAnalytics> {
  return request<ProjectAnalytics>(API_ROUTES.analytics.projects, {
    query: { period_days: periodDays },
  });
}

export function getUserAnalytics(): Promise<UserAnalytics> {
  return request<UserAnalytics>(API_ROUTES.analytics.users);
}
