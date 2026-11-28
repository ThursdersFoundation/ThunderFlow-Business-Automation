/**
 * Executions feature — service layer
 */
import { apiClient } from "@/lib/api-client";
import type {
  Execution,
  ExecutionListResponse,
  ExecutionQuery,
} from "../types/execution.types";

const BASE = "/api/executions";

export const executionService = {
  async list(query: ExecutionQuery = {}): Promise<ExecutionListResponse> {
    return apiClient.get<ExecutionListResponse>(BASE, {
      workflowId: query.workflowId,
      status: query.status,
      triggeredBy: query.triggeredBy,
      since: query.since,
      until: query.until,
      page: query.page,
      pageSize: query.pageSize,
      sortBy: query.sortBy,
      sortDir: query.sortDir,
    });
  },

  async get(id: string): Promise<Execution> {
    return apiClient.get<Execution>(`${BASE}/${id}`);
  },

  async cancel(id: string): Promise<Execution> {
    return apiClient.post<Execution>(`${BASE}/${id}/cancel`, {});
  },

  async retry(id: string): Promise<Execution> {
    return apiClient.post<Execution>(`${BASE}/${id}/retry`, {});
  },

  async rerun(id: string): Promise<Execution> {
    return apiClient.post<Execution>(`${BASE}/${id}/rerun`, {});
  },

  async getStepOutput(executionId: string, stepId: string): Promise<unknown> {
    return apiClient.get<unknown>(`${BASE}/${executionId}/steps/${stepId}/output`);
  },

  async streamLogs(
    executionId: string,
    onMessage: (line: string) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    // Server-Sent Events endpoint. Browser-native EventSource doesn't support
    // auth headers, so we read the response stream manually.
    const response = await fetch(`${process.env.NEXT_PUBLIC_APP_URL ?? ""}/api/executions/${executionId}/logs`, {
      headers: { Accept: "text/event-stream" },
      signal,
    });
    if (!response.body) throw new Error("Streaming not supported");
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n");
      buffer = lines.pop() ?? "";
      for (const line of lines) {
        if (line.startsWith("data: ")) {
          onMessage(line.slice(6));
        }
      }
    }
  },
};
