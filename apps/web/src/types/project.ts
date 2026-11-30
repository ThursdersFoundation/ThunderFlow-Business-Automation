/** Project types (schemas/project.py + core/constants.py). */

export type ProjectStatus =
  | "draft"
  | "pending_approval"
  | "active"
  | "on_hold"
  | "completed"
  | "archived";

export type ProjectPriority = "low" | "medium" | "high" | "critical";

export interface Project {
  id: number;
  name: string;
  code: string;
  description: string | null;
  status: ProjectStatus;
  priority: ProjectPriority;
  progress: number;
  owner_id: number;
  budget: string | null;
  start_date: string | null;
  due_date: string | null;
  completed_at: string | null;
  owner_name: string | null;
  member_ids: number[];
  member_count: number;
  is_overdue: boolean;
  created_at: string;
}

export interface ProjectCreatePayload {
  name: string;
  code?: string;
  description?: string | null;
  priority?: ProjectPriority;
  budget?: number | null;
  start_date?: string | null;
  due_date?: string | null;
  member_ids?: number[];
  progress?: number;
}

export interface ProjectUpdatePayload {
  name?: string;
  description?: string | null;
  status?: ProjectStatus;
  priority?: ProjectPriority;
  budget?: number | null;
  progress?: number;
  start_date?: string | null;
  due_date?: string | null;
}
