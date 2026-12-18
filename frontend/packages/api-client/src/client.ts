import type { ApiErrorEnvelope } from "./types";

/** Error raised for any non-2xx backend response, carrying the canonical envelope. */
export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly requestId: string;
  readonly details?: unknown;

  constructor(status: number, envelope: ApiErrorEnvelope) {
    super(envelope.error.message || `API request failed with status ${status}`);
    this.name = "ApiError";
    this.status = status;
    this.code = envelope.error.code;
    this.requestId = envelope.error.request_id;
    this.details = envelope.error.details;
  }
}

/** Minimal fetch-like type so tests can inject a stub. */
export type FetchLike = (input: string, init?: RequestInit) => Promise<Response>;

export interface AngazaClientOptions {
  /** Base URL without trailing slash, e.g. "" (same origin) or "http://localhost:8000". */
  baseUrl?: string;
  /** Injectable fetch (tests). Defaults to globalThis.fetch. */
  fetch?: FetchLike;
  /** Supplies the Bearer access token when present. */
  getAccessToken?: () => string | null | undefined;
}

/**
 * Thin fetch wrapper for the ANGAZA REST API. Handles JSON bodies, Bearer
 * auth, the anti-CSRF header for cookie endpoints (IDENTITY_DESIGN §4) and
 * the RFC-7807-style error envelope. Framework-free on purpose: usable from
 * any of the five apps.
 */
export class AngazaClient {
  private readonly baseUrl: string;
  private readonly fetchLike: FetchLike;
  private readonly getAccessToken: () => string | null | undefined;

  constructor(options: AngazaClientOptions = {}) {
    this.baseUrl = (options.baseUrl ?? "").replace(/\/+$/, "");
    this.fetchLike = options.fetch ?? ((input, init) => fetch(input, init));
    this.getAccessToken = options.getAccessToken ?? (() => null);
  }

  async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    headers.set("Accept", "application/json");
    if (init.body !== undefined && !headers.has("Content-Type")) {
      headers.set("Content-Type", "application/json");
    }
    const token = this.getAccessToken();
    if (token) headers.set("Authorization", `Bearer ${token}`);
    // Anti-CSRF custom header required by the cookie-carrying endpoints
    // (refresh/logout) — harmless elsewhere.
    headers.set("X-Requested-With", "angaza");

    const response = await this.fetchLike(`${this.baseUrl}${path}`, { ...init, headers });

    if (response.status === 204) {
      return undefined as T;
    }

    const text = await response.text();
    let body: unknown = {};
    if (text) {
      try {
        body = JSON.parse(text);
      } catch {
        body = undefined; // non-JSON body (e.g. proxy plain-text error page)
      }
    }

    if (!response.ok) {
      const envelope = body as ApiErrorEnvelope;
      if (envelope && typeof envelope.error === "object" && envelope.error !== null) {
        throw new ApiError(response.status, envelope);
      }
      // Non-envelope failure (proxy, gateway, …) — normalize it.
      throw new ApiError(response.status, {
        error: {
          code: `HTTP_${response.status}`,
          message: `Request failed: ${response.status}`,
          request_id: "",
        },
      });
    }
    return body as T;
  }

  get<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: "GET" });
  }

  post<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "POST",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  }

  patch<T>(path: string, body?: unknown): Promise<T> {
    return this.request<T>(path, {
      method: "PATCH",
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  }

  delete<T>(path: string): Promise<T> {
    return this.request<T>(path, { method: "DELETE" });
  }
}
