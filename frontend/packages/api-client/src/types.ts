/**
 * Response/request types for every endpoint that exists in the verified
 * backend OpenAPI (openapi/openapi.json, dumped from `angaza.main:app` —
 * ANGAZA API 0.2.0, M1 + M2).
 *
 * IMPORTANT SCOPE NOTE: the backend currently implements health, auth,
 * admin org/store/user listing and the M2 camera registry. Customer-facing
 * commerce endpoints (public store discovery, product catalogue, live
 * sessions, cart, orders) DO NOT EXIST yet and are deliberately absent here —
 * this client must never invent them. When they land in the backend, extend
 * this file from the refreshed OpenAPI dump.
 */

/* ---- Health (root level, no /api/v1 prefix) ----------------------------- */

export interface HealthStatus {
  status: string;
  service: string;
  version: string;
}

export interface ReadinessStatus {
  status: string;
  checks: Record<string, string>;
}

/* ---- Auth (POST /api/v1/auth/*, GET /api/v1/auth/me) -------------------- */

export interface LoginRequest {
  email: string;
  password: string;
}

export interface StaffUser {
  id: string;
  email: string;
  full_name: string;
  is_platform_admin: boolean;
}

export interface LoginResponse {
  access_token: string;
  token_type: "Bearer";
  expires_at: string;
  user: StaffUser;
}

export interface RefreshResponse {
  access_token: string;
  token_type: "Bearer";
  expires_at: string;
}

export interface LogoutResponse {
  revoked: boolean;
}

export interface CustomerTokenRequest {
  /** Store slug (D-6: no OTP in the MVP). */
  store_slug: string;
}

export interface CustomerTokenResponse {
  guest_token: string;
  token_type: "Bearer";
  expires_at: string;
  guest_identity_id: string;
  store_id: string;
}

export type MeResponse =
  | {
      audience: "staff";
      id: string;
      email: string;
      full_name: string;
      is_platform_admin: boolean;
      permissions: string[];
    }
  | {
      audience: "customer";
      guest_identity_id: string;
      store_id: string;
      display_label: string;
      permissions: string[];
    };

/* ---- Admin: org stores / store users (staff, permission-guarded) --------- */

export interface StoreSummary {
  id: string;
  name: string;
  slug: string;
  store_code: string;
  is_active: boolean;
}

export interface OrgStoresResponse {
  organization_id: string;
  stores: StoreSummary[];
}

export interface StoreUsersResponse {
  store_id: string;
  users: Array<{
    id: string;
    email: string;
    full_name: string;
  }>;
}

/* ---- Admin: camera registry + presets (M2) ------------------------------- */

export interface Camera {
  id: string;
  store_id: string;
  name: string;
  provider_type: string;
  status: string;
  camera_metadata: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface CameraListResponse {
  store_id: string;
  cameras: Camera[];
}

export interface CameraCreateRequest {
  name: string;
  provider_type?: string;
  camera_metadata?: Record<string, unknown>;
}

export interface CameraUpdateRequest {
  name?: string;
  camera_metadata?: Record<string, unknown>;
}

export interface CameraTestResponse {
  camera_id: string;
  provider: string;
  status: string;
  details: Record<string, unknown>;
}

export interface CameraPreset {
  id: string;
  camera_id: string;
  name: string;
  description: string | null;
  settings: Record<string, unknown>;
  created_at: string;
  updated_at: string;
}

export interface CameraPresetListResponse {
  camera_id: string;
  presets: CameraPreset[];
}

export interface CameraPresetCreateRequest {
  name: string;
  description?: string;
  settings?: Record<string, unknown>;
}

export interface CameraPresetUpdateRequest {
  name?: string;
  description?: string;
  settings?: Record<string, unknown>;
}

/* ---- Error envelope (RFC-7807-style, core/errors.py) --------------------- */

export interface ApiErrorEnvelope {
  error: {
    code: string;
    message: string;
    request_id: string;
    details?: unknown;
  };
}
