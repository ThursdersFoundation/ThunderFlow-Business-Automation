/** Application settings service. */

import { API_ROUTES } from "@/lib/constants";
import { request } from "./api";
import type { Setting, SettingValue, SettingsBulkPayload } from "@/types/settings";

export function listSettings(category?: string): Promise<Setting[]> {
  return request<Setting[]>(API_ROUTES.settings, { query: { category } });
}

export function getSetting(key: string): Promise<Setting> {
  return request<Setting>(`${API_ROUTES.settings}/${key}`);
}

export function updateSetting(key: string, value: SettingValue): Promise<Setting> {
  return request<Setting>(`${API_ROUTES.settings}/${key}`, { method: "PUT", body: { value } });
}

export function updateSettingsBulk(payload: SettingsBulkPayload): Promise<Setting[]> {
  return request<Setting[]>(API_ROUTES.settings, { method: "PUT", body: payload });
}
