import { AngazaClient } from "@angaza/api-client";

/**
 * The Shopper PWA's single API seam.
 *
 * The backend (M1 + M2) currently exposes health, auth and staff admin/camera
 * endpoints — no customer-facing commerce endpoints yet (see
 * packages/api-client/openapi/openapi.json). This factory therefore exists
 * so the future shopper flows (store discovery, catalogue, live sessions,
 * cart, orders — to be wired as the backend ships them) have exactly one
 * place to pick up a configured client. The landing page itself makes NO API
 * calls: nothing on it is represented as live production data.
 *
 * `VITE_API_BASE_URL` points at the backend root (e.g. http://localhost:8000
 * or the deployed origin); empty string = same origin (dev proxy forwards
 * /api, /healthz, /readyz to localhost:8000 — see vite.config.ts).
 */
export function createShopperApiClient(): AngazaClient {
  const baseUrl = import.meta.env.VITE_API_BASE_URL ?? "";
  return new AngazaClient({ baseUrl });
}
