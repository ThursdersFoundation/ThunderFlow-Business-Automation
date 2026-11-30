/** API transport types mirroring the backend envelopes (schemas/common.py). */

export interface PageMeta {
  page: number;
  size: number;
  total: number;
  pages: number;
}

export interface Paginated<T> {
  items: T[];
  meta: PageMeta;
}

export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details?: unknown;
  };
}

export interface MessageResponse {
  message: string;
}
