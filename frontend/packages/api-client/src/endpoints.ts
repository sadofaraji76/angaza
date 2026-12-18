import type { AngazaClient } from "./client";
import type {
  Camera,
  CameraCreateRequest,
  CameraListResponse,
  CameraPreset,
  CameraPresetCreateRequest,
  CameraPresetListResponse,
  CameraPresetUpdateRequest,
  CameraTestResponse,
  CameraUpdateRequest,
  CustomerTokenRequest,
  CustomerTokenResponse,
  HealthStatus,
  LoginRequest,
  LoginResponse,
  LogoutResponse,
  MeResponse,
  OrgStoresResponse,
  ReadinessStatus,
  RefreshResponse,
  StoreUsersResponse,
} from "./types";

/**
 * Endpoint functions for every path in the verified backend OpenAPI
 * (openapi/openapi.json). Nothing beyond those paths exists on the client —
 * on purpose. See the package README for scope.
 */

/* ---- Health (root level) -------------------------------------------------- */

export function healthz(client: AngazaClient): Promise<HealthStatus> {
  return client.get("/healthz");
}

export function readyz(client: AngazaClient): Promise<ReadinessStatus> {
  return client.get("/readyz");
}

/* ---- Auth ----------------------------------------------------------------- */

export function login(
  client: AngazaClient,
  body: LoginRequest,
): Promise<LoginResponse> {
  return client.post<LoginResponse>("/api/v1/auth/login", body);
}

export function refresh(client: AngazaClient): Promise<RefreshResponse> {
  return client.post<RefreshResponse>("/api/v1/auth/refresh");
}

export function logout(client: AngazaClient): Promise<LogoutResponse> {
  return client.post<LogoutResponse>("/api/v1/auth/logout");
}

export function customerToken(
  client: AngazaClient,
  body: CustomerTokenRequest,
): Promise<CustomerTokenResponse> {
  return client.post<CustomerTokenResponse>("/api/v1/auth/customer-token", body);
}

export function me(client: AngazaClient): Promise<MeResponse> {
  return client.get<MeResponse>("/api/v1/auth/me");
}

/* ---- Admin: organizations, stores, users (staff-only) ---------------------- */

export function listOrgStores(
  client: AngazaClient,
  orgId: string,
): Promise<OrgStoresResponse> {
  return client.get<OrgStoresResponse>(`/api/v1/admin/orgs/${orgId}/stores`);
}

export function listStoreUsers(
  client: AngazaClient,
  storeId: string,
): Promise<StoreUsersResponse> {
  return client.get<StoreUsersResponse>(`/api/v1/admin/stores/${storeId}/users`);
}

/* ---- Admin: camera registry + presets (M2, staff-only) ---------------------- */

export function listStoreCameras(
  client: AngazaClient,
  storeId: string,
): Promise<CameraListResponse> {
  return client.get<CameraListResponse>(`/api/v1/admin/stores/${storeId}/cameras`);
}

export function createStoreCamera(
  client: AngazaClient,
  storeId: string,
  body: CameraCreateRequest,
): Promise<Camera> {
  return client.post<Camera>(`/api/v1/admin/stores/${storeId}/cameras`, body);
}

export function updateCamera(
  client: AngazaClient,
  cameraId: string,
  body: CameraUpdateRequest,
): Promise<Camera> {
  return client.patch<Camera>(`/api/v1/admin/cameras/${cameraId}`, body);
}

export function deleteCamera(
  client: AngazaClient,
  cameraId: string,
): Promise<void> {
  return client.delete<void>(`/api/v1/admin/cameras/${cameraId}`);
}

export function testCamera(
  client: AngazaClient,
  cameraId: string,
): Promise<CameraTestResponse> {
  return client.post<CameraTestResponse>(`/api/v1/admin/cameras/${cameraId}/test`);
}

export function listCameraPresets(
  client: AngazaClient,
  cameraId: string,
): Promise<CameraPresetListResponse> {
  return client.get<CameraPresetListResponse>(`/api/v1/admin/cameras/${cameraId}/presets`);
}

export function createCameraPreset(
  client: AngazaClient,
  cameraId: string,
  body: CameraPresetCreateRequest,
): Promise<CameraPreset> {
  return client.post<CameraPreset>(`/api/v1/admin/cameras/${cameraId}/presets`, body);
}

export function updateCameraPreset(
  client: AngazaClient,
  presetId: string,
  body: CameraPresetUpdateRequest,
): Promise<CameraPreset> {
  return client.patch<CameraPreset>(`/api/v1/admin/presets/${presetId}`, body);
}

export function deleteCameraPreset(
  client: AngazaClient,
  presetId: string,
): Promise<void> {
  return client.delete<void>(`/api/v1/admin/presets/${presetId}`);
}
