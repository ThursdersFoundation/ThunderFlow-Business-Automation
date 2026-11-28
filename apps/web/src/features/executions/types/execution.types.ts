/**
 * Executions feature — type definitions
 * Shapes for execution records, step timeline, and list queries.
 */

export type ExecutionStatus =
  | "queued"
  | "running"
  | "completed"
  | "failed"
  | "cancelled"
  | "timed_out"
  | "awaiting_approval";

export type StepStatus =
  | "pending"
  | "running"
  | "completed"
  | "failed"
  | "skipped"
  | "cancelled";

export interface ExecutionStep {
  id: string;
  /** ID of the workflow node this step corresponds to. */
  nodeId: string;
  /** Display label copied from the node at execution time. */
  label: string;
  status: StepStatus;
  /** ISO timestamp — when the step started. */
  startedAt: string | null;
  /** ISO timestamp — when the step finished. */
  finishedAt: string | null;
  /** Duration in milliseconds. */
  durationMs: number | null;
  /** Step output, if completed; truncated for display. */
  output?: unknown;
  /** Error message, if failed. */
  error?: string;
  /** Retry attempt number, 0-indexed. */
  attempt: number;
}

export interface Execution {
  id: string;
  workflowId: string;
  workflowName: string;
  status: ExecutionStatus;
  /** ISO timestamp the run entered the queue. */
  queuedAt: string;
  /** ISO timestamp the run actually started. */
  startedAt: string | null;
  /** ISO timestamp the run reached a terminal state. */
  finishedAt: string | null;
  /** Wall-clock duration in ms. */
  durationMs: number | null;
  /** Who or what started the run. */
  triggeredBy: "user" | "schedule" | "webhook" | "event" | "integration" | "api";
  /** Actor name for display. */
  triggerActor: string;
  /** Input passed to the trigger. */
  input?: unknown;
  /** Final output of the workflow. */
  output?: unknown;
  /** Error message if the run failed. */
  error?: string;
  /** Per-step timeline. */
  steps: ExecutionStep[];
  /** Total tokens consumed by sandboxed script steps. */
  tokensUsed: number;
  /** Approximate cost in USD for this run. */
  costUsd: number;
  /** Workflow version this run executed against. */
  workflowVersion: number;
}

export interface ExecutionListItem {
  id: string;
  workflowId: string;
  workflowName: string;
  status: ExecutionStatus;
  queuedAt: string;
  startedAt: string | null;
  finishedAt: string | null;
  durationMs: number | null;
  triggeredBy: Execution["triggeredBy"];
  triggerActor: string;
}

export interface ExecutionListResponse {
  items: ExecutionListItem[];
  total: number;
  page: number;
  pageSize: number;
}

export interface ExecutionQuery {
  workflowId?: string;
  status?: ExecutionStatus;
  triggeredBy?: Execution["triggeredBy"];
  /** Filter runs started on or after this ISO timestamp. */
  since?: string;
  /** Filter runs started on or before this ISO timestamp. */
  until?: string;
  page?: number;
  pageSize?: number;
  sortBy?: "queuedAt" | "durationMs" | "status";
  sortDir?: "asc" | "desc";
}
