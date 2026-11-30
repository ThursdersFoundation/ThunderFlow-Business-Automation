/** Notification types (schemas/notification.py). */

import type { NotificationType } from "./index";

export interface Notification {
  id: number;
  type: NotificationType;
  title: string;
  message: string;
  is_read: boolean;
  read_at: string | null;
  related_type: string | null;
  related_id: number | null;
  created_at: string;
}

export interface AnnouncementPayload {
  title: string;
  message: string;
  type?: NotificationType;
}
