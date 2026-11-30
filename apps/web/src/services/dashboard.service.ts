/** Dashboard service. */

import { API_ROUTES } from "@/lib/constants";
import { request } from "./api";
import type { ActivityItem, DashboardSummary } from "@/types/dashboard";

export function getSummary(): Promise<DashboardSummary> {
  return request<DashboardSummary>(API_ROUTES.dashboard.summary);
}

export function getActivity(limit = 10): Promise<ActivityItem[]> {
  return request<ActivityItem[]>(API_ROUTES.dashboard.activity, { query: { limit } });
}
