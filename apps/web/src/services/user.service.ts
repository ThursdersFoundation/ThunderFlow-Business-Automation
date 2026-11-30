/** User management service. */

import { API_ROUTES } from "@/lib/constants";
import { request } from "./api";
import type { MessageResponse, Paginated } from "@/types/api";
import type { User, UserCreatePayload, UserUpdatePayload } from "@/types/user";

export interface UserListQuery {
  page?: number;
  size?: number;
  q?: string;
}

export function listUsers(query: UserListQuery = {}): Promise<Paginated<User>> {
  return request<Paginated<User>>(API_ROUTES.users, { query });
}

export function getUser(id: number): Promise<User> {
  return request<User>(`${API_ROUTES.users}/${id}`);
}

export function createUser(payload: UserCreatePayload): Promise<User> {
  return request<User>(API_ROUTES.users, { method: "POST", body: payload });
}

export function updateUser(id: number, payload: UserUpdatePayload): Promise<User> {
  return request<User>(`${API_ROUTES.users}/${id}`, { method: "PATCH", body: payload });
}

export function deactivateUser(id: number): Promise<MessageResponse> {
  return request<MessageResponse>(`${API_ROUTES.users}/${id}`, { method: "DELETE" });
}
