import { describe, expect, it } from "vitest";
import { AngazaClient, ApiError, healthz, login, me, customerToken } from "../src";

function jsonResponse(status: number, body: unknown): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("AngazaClient", () => {
  it("sends JSON bodies with the anti-CSRF header and Bearer token", async () => {
    const calls: Array<{ path: string; init: RequestInit | undefined }> = [];
    const client = new AngazaClient({
      baseUrl: "http://localhost:8000",
      getAccessToken: () => "tok123",
      fetch: async (path, init) => {
        calls.push({ path, init });
        return jsonResponse(200, {
          access_token: "a",
          token_type: "Bearer",
          expires_at: "2026-12-19T00:00:00Z",
          user: { id: "u1", email: "e@x", full_name: "N", is_platform_admin: false },
        });
      },
    });

    await login(client, { email: "e@x", password: "secret" });

    expect(calls).toHaveLength(1);
    const call = calls[0];
    if (!call) throw new Error("expected exactly one request");
    expect(call.path).toBe("http://localhost:8000/api/v1/auth/login");
    const headers = new Headers(call.init?.headers);
    expect(headers.get("Content-Type")).toBe("application/json");
    expect(headers.get("Authorization")).toBe("Bearer tok123");
    expect(headers.get("X-Requested-With")).toBe("angaza");
    expect(call.init?.method).toBe("POST");
    expect(JSON.parse(call.init?.body as string)).toEqual({
      email: "e@x",
      password: "secret",
    });
  });

  it("returns typed health data", async () => {
    const client = new AngazaClient({
      fetch: async () =>
        jsonResponse(200, { status: "ok", service: "angaza-backend", version: "0.2.0" }),
    });
    const health = await healthz(client);
    expect(health).toEqual({ status: "ok", service: "angaza-backend", version: "0.2.0" });
  });

  it("unwraps the error envelope into ApiError", async () => {
    const client = new AngazaClient({
      fetch: async () =>
        jsonResponse(401, {
          error: {
            code: "AUTH_REQUIRED",
            message: "Authentication required.",
            request_id: "req-42",
          },
        }),
    });
    const err = await me(client).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    const apiError = err as ApiError;
    expect(apiError.status).toBe(401);
    expect(apiError.code).toBe("AUTH_REQUIRED");
    expect(apiError.requestId).toBe("req-42");
    expect(apiError.message).toBe("Authentication required.");
  });

  it("normalizes non-envelope failures (e.g. gateway errors)", async () => {
    const client = new AngazaClient({
      fetch: async () => new Response("Bad Gateway", { status: 502 }),
    });
    const err = await healthz(client).catch((e: unknown) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect((err as ApiError).status).toBe(502);
    expect((err as ApiError).code).toBe("HTTP_502");
  });

  it("mints a store-scoped guest token (customer-token, D-6: no OTP)", async () => {
    const client = new AngazaClient({
      fetch: async () =>
        jsonResponse(200, {
          guest_token: "g",
          token_type: "Bearer",
          expires_at: "2026-12-19T00:00:00Z",
          guest_identity_id: "gi",
          store_id: "si",
        }),
    });
    const res = await customerToken(client, { store_slug: "duka-la-mji" });
    expect(res.store_id).toBe("si");
    expect(res.token_type).toBe("Bearer");
  });
});
