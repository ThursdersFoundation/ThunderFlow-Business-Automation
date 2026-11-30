/** Dashboard types (schemas/dashboard.py). */

import type { Project } from "./project";

export interface DashboardSummary {
  total_projects: number;
  active_projects: number;
  completed_projects: number;
  overdue_projects: number;
  my_projects: number;
  total_users: number;
  unread_notifications: number;
  by_status: Record<string, number>;
  recent_projects: Project[];
  upcoming_deadlines: Project[];
}

export interface ActivityItem {
  id: number;
  action: string;
  resource_type: string;
  resource_id: string | null;
  user_id: number | null;
  user_name: string | null;
  detail: Record<string, unknown> | null;
  created_at: string;
}
