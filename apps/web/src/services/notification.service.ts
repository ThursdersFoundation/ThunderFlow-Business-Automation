/** Notification service. */

import { API_ROUTES } from "@/lib/constants";
import { request } from "./api";
import type { MessageResponse, Paginated } from "@/types/api";
import type { AnnouncementPayload, Notification } from "@/types/notification";

export function listNotifications(
  page = 1,
  size = 20,
  unreadOnly = false,
): Promise<Paginated<Notification>> {
  return request<Paginated<Notification>>(API_ROUTES.notifications.root, {
    query: { page, size, unread: unreadOnly },
  });
}

export function getUnreadCount(): Promise<{ count: number }> {
  return request<{ count: number }>(API_ROUTES.notifications.unreadCount);
}

export function markRead(id: number): Promise<Notification> {
  return request<Notification>(`${API_ROUTES.notifications.root}/${id}`, {
    method: "PATCH",
    body: { is_read: true },
  });
}

export function markAllRead(): Promise<MessageResponse> {
  return request<MessageResponse>(API_ROUTES.notifications.readAll, { method: "POST" });
}

export function markBulkRead(ids: number[]): Promise<MessageResponse> {
  return request<MessageResponse>(API_ROUTES.notifications.readBulk, {
    method: "POST",
    body: { ids },
  });
}

export function broadcastAnnouncement(payload: AnnouncementPayload): Promise<MessageResponse> {
  return request<MessageResponse>(API_ROUTES.notifications.announcements, {
    method: "POST",
    body: payload,
  });
}
