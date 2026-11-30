/** Settings types (schemas/settings.py). */

export type SettingValue = string | number | boolean | Record<string, unknown> | null;

export interface Setting {
  key: string;
  value: SettingValue;
  category: string;
  description: string | null;
  updated_at?: string | null;
}

export interface SettingUpdatePayload {
  value: SettingValue;
}

export interface SettingsBulkPayload {
  items: { key: string; value: SettingValue }[];
}
