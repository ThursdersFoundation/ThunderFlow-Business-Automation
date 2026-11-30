/** Analytics types (schemas/analytics.py). */

export interface TimeSeriesPoint {
  label: string;
  created: number;
  completed: number;
}

export interface ProjectAnalytics {
  period_days: number;
  total_projects: number;
  completion_rate: number;
  avg_progress: number;
  overdue_projects: number;
  by_status: Record<string, number>;
  by_priority: Record<string, number>;
  monthly: TimeSeriesPoint[];
}

export interface OwnerStat {
  user_id: number;
  name: string;
  project_count: number;
}

export interface UserAnalytics {
  total_users: number;
  active_users: number;
  new_users_last_30d: number;
  by_role: Record<string, number>;
  top_project_owners: OwnerStat[];
}
