/** Leveled logger with a static prefix — no-ops in production for debug/info. */

import { env } from "./env";

type Level = "debug" | "info" | "warn" | "error";

function emit(level: Level, scope: string, args: unknown[]): void {
  if (env.isProduction && (level === "debug" || level === "info")) return;
  const prefix = `[${env.appName}:${scope}]`;
  if (level === "error") console.error(prefix, ...args);
  else if (level === "warn") console.warn(prefix, ...args);
  else if (level === "info") console.info(prefix, ...args);
  else console.log(prefix, ...args);
}

export interface Logger {
  debug: (...args: unknown[]) => void;
  info: (...args: unknown[]) => void;
  warn: (...args: unknown[]) => void;
  error: (...args: unknown[]) => void;
}

export function createLogger(scope: string): Logger {
  return {
    debug: (...args) => emit("debug", scope, args),
    info: (...args) => emit("info", scope, args),
    warn: (...args) => emit("warn", scope, args),
    error: (...args) => emit("error", scope, args),
  };
}

export const logger = createLogger("app");
