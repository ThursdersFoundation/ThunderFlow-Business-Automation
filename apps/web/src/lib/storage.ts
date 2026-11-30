/**
 * Safe localStorage wrapper — JSON typed values, SSR-safe (no window crash),
 * with an in-memory fallback when storage is unavailable (private mode).
 */

const memory = new Map<string, string>();

function available(): boolean {
  try {
    return typeof window !== "undefined" && !!window.localStorage;
  } catch {
    return false;
  }
}

export function readString(key: string): string | null {
  if (!available()) return memory.get(key) ?? null;
  try {
    return window.localStorage.getItem(key);
  } catch {
    return memory.get(key) ?? null;
  }
}

export function writeString(key: string, value: string): void {
  memory.set(key, value);
  if (!available()) return;
  try {
    window.localStorage.setItem(key, value);
  } catch {
    /* quota or privacy mode — memory copy already saved */
  }
}

export function remove(key: string): void {
  memory.delete(key);
  if (!available()) return;
  try {
    window.localStorage.removeItem(key);
  } catch {
    /* ignore */
  }
}

export function read<T>(key: string): T | null {
  const raw = readString(key);
  if (raw === null) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}

export function write<T>(key: string, value: T): void {
  try {
    writeString(key, JSON.stringify(value));
  } catch {
    /* non-serializable value — ignore */
  }
}

export const storage = { read, write, remove, readString, writeString };
