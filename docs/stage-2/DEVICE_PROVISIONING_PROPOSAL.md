# Device Provisioning Proposal (Stage 2–3)

Date: 2026-12-21
Status: Proposal
Owner: Angaza

## Problem

M2 (`cameras` module) has a camera registry and presets, but no documented flow for how a
physical device moves from "in a box" to "streaming on store X". The partnership strategy
adds a partner-supplied camera model; the flow needs to be explicit so that:

- the HardwareAsset (asset record) and the Camera (operational device) stay separate
- no camera can stream for an unknown serial
- financing / warranty follow the asset, not the stream

## Asset lifecycle

    ┌──────────┐   ┌────────────┐   ┌──────────┐   ┌──────────┐
    │ in_stock │──▶│ in_transit │──▶│ deployed │──▶│ returned │──▶ (back to in_stock)
    └──────────┘   └────────────┘   └──────────┘   └──────────┘
          │                                │
          └──────────── (retire) ──────────┴──────▶┌─────────┐
                                                   │ retired │
                                                   └─────────┘

Status transitions are audited (`audit_logs`).

## Asset vs Camera

- **HardwareAsset** — the physical device as inventory / financing / warranty record.
  Owned by the platform; may be deployed to a store; may be financed to a store.
- **Camera** (M2 `cameras` module) — the operational device that a Store uses for live
  sessions. Created when an asset is paired at a store.
- Link: `HardwareAsset.camera_id` (nullable FK to `cameras.id`).
- Rule: a Camera cannot be created without a corresponding asset in the registry.

## API surface (Stage 2)

All endpoints are admin-scoped (`require_permission("hardware:manage")` — new permission).

    POST   /api/v1/admin/hardware-assets                 create asset (in_stock)
    GET    /api/v1/admin/hardware-assets                 list (filter: status, store_id)
    GET    /api/v1/admin/hardware-assets/{id}            detail
    PATCH  /api/v1/admin/hardware-assets/{id}            edit metadata (no status change)
    POST   /api/v1/admin/hardware-assets/{id}/deploy     assign to store (→ in_transit, then deployed)
    POST   /api/v1/admin/hardware-assets/{id}/return     return to warehouse (→ returned, then in_stock)
    POST   /api/v1/admin/hardware-assets/{id}/retire     end of life (→ retired)
    POST   /api/v1/admin/hardware-assets/{id}/pair       link to a Camera (creates or attaches)

### Cross-tenant rule

If a caller's tenant does not own the asset or the target store, respond **404** (never 403) and write an audit probe row. Same rule as M1/Stage 1A.

## Pairing — manual (Stage 2)

1. Admin creates the Camera via the existing M2 flow (store-scoped).
2. Admin calls `POST /api/v1/admin/hardware-assets/{id}/pair` with `{ "camera_id": "..." }`.
3. Server validates:
   - asset is `deployed` and `store_id == camera.store_id`
   - asset.camera_id is null (not already paired)
   - camera is not already linked to another asset
4. Sets `asset.camera_id = camera_id`; audit row.

This is sufficient for a small pilot.

## Pairing — QR (Stage 3, optional)

If the partner camera ships with a serial + one-time pairing code (QR or sealed envelope):

1. Admin calls `POST /api/v1/admin/hardware-assets/{id}/pair` with
   `{ "pairing_code": "...", "camera_name": "..." }`.
2. Server verifies `pairing_code` against the partner's pairing API (or a pre-loaded list).
3. Server creates the `Camera` record under the store, sets `asset.camera_id`.
4. Pairing code is one-time-use; failure returns 404 (do not leak whether the code exists).

Store the pairing-code hash if kept locally; never the raw code.

## Rules (enforced in Stage 2)

- **No unregistered device.** A Camera cannot be paired unless its asset exists and is
  `deployed` to the same store.
- **Status is monotonic.** `in_stock → in_transit → deployed`. `returned` only from
  `deployed`. `retired` only from `in_stock` or `returned`.
- **Financing is separate.** `financed_to_store_id` / `financed_amount_cents` /
  `financed_until` / `financing_terms` are independent of asset deployment. A store can
  hold a financed asset that is `deployed` to a different store (e.g. cross-store
  transfer under finance).
- **Warranty** follows the asset (`warranty_expires_at`).
- **Audit** every state transition.
- **Soft delete** on the asset only after `retired`.

## Permissions (RBAC)

New permission: `hardware:manage` — granted to `platform_admin` (already has full
catalog) and to `org_manager` (org-scoped: only assets assigned to their org's stores).

No new role is needed for Stage 2. Partner/reseller roles remain Stage 7.

## Tests (Stage 2 preview — to add when Stage 2 begins)

- T-HW-01 create asset → status `in_stock`, audit row
- T-HW-02 list assets → org-scoped for org_manager; platform_admin sees all
- T-HW-03 deploy → status transitions, store_id set
- T-HW-04 pair — success; rejects unregistered camera, mismatched store, double pair
- T-HW-05 return → status `returned`, then `in_stock`
- T-HW-06 retire — status `retired`, requires prior state
- T-HW-07 cross-tenant access → 404 + audit probe
- T-HW-08 permission gate → 403 without `hardware:manage`
- T-HW-09 invalid transition → 409 `HARDWARE_INVALID_TRANSITION`
- T-HW-10 financing fields persisted + readable

## Out of scope (deferred)

- Automatic provisioning by the partner cloud (partner API) — Stage 8
- QR pairing — Stage 3 (only if the pilot shows a manual pain point)
- Warranty RMA flow — Stage 8 (spreadsheet in Stage 2)
- Multi-entity billing / invoicing of financed assets — Stage 8

## Decision required before Stage 2

- **D-2 (media provider)** — determines whether `HardwareCameraProvider` for partner
  cameras is in Stage 2 or Stage 3. If D-2 lands before Stage 2, provider implementation
  moves into Stage 2.
