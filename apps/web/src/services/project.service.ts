/** Project service — CRUD, membership and approval endpoints. */

import { API_ROUTES } from "@/lib/constants";
import { request } from "./api";
import type { MessageResponse, Paginated } from "@/types/api";
import type {
  Project,
  ProjectCreatePayload,
  ProjectStatus,
  ProjectUpdatePayload,
} from "@/types/project";

export interface ProjectListQuery {
  page?: number;
  size?: number;
  status?: ProjectStatus;
  priority?: string;
  owner_id?: number;
  q?: string;
}

export function listProjects(query: ProjectListQuery = {}): Promise<Paginated<Project>> {
  return request<Paginated<Project>>(API_ROUTES.projects, {
    query: { ...query, status: query.status as string | undefined },
  });
}

export function overdueProjects(): Promise<Project[]> {
  return request<Project[]>(`${API_ROUTES.projects}/overdue`);
}

export function myProjects(): Promise<Project[]> {
  return request<Project[]>(`${API_ROUTES.projects}/mine`);
}

export function getProject(id: number): Promise<Project> {
  return request<Project>(`${API_ROUTES.projects}/${id}`);
}

export function createProject(payload: ProjectCreatePayload): Promise<Project> {
  return request<Project>(API_ROUTES.projects, { method: "POST", body: payload });
}

export function updateProject(id: number, payload: ProjectUpdatePayload): Promise<Project> {
  return request<Project>(`${API_ROUTES.projects}/${id}`, { method: "PATCH", body: payload });
}

export function deleteProject(id: number): Promise<MessageResponse> {
  return request<MessageResponse>(`${API_ROUTES.projects}/${id}`, { method: "DELETE" });
}

export function addMember(projectId: number, userId: number, role = "contributor"): Promise<Project> {
  return request<Project>(`${API_ROUTES.projects}/${projectId}/members`, {
    method: "POST",
    body: { user_id: userId, role },
  });
}

export function removeMember(projectId: number, userId: number): Promise<MessageResponse> {
  return request<MessageResponse>(`${API_ROUTES.projects}/${projectId}/members/${userId}`, {
    method: "DELETE",
  });
}

export function submitForApproval(projectId: number): Promise<Project> {
  return request<Project>(`${API_ROUTES.projects}/${projectId}/submit-approval`, { method: "POST" });
}

export function decideApproval(projectId: number, approved: boolean, comment?: string): Promise<Project> {
  return request<Project>(`${API_ROUTES.projects}/${projectId}/approval`, {
    method: "POST",
    body: { approved, comment },
  });
}
