# IMPLEMENTATION_PLAN.md — ANGAZA Phased Delivery Roadmap

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §6 (M1 scope control)**

Each phase ends with the 7-point report from the master brief (§13). A phase
is **done** only when every acceptance criterion (AC) passes and the CI gates
(TESTING.md §6) are green. **No implementation may begin until the Project
Owner approves this revised package** (review §9).

## Milestone M1 — first executable milestone (backend foundation ONLY)

**Scope is controlled by review §6** — tooling, config, async DB,
org/store/user/role models, TenantContext/TenantRepository, auth foundations
(JWT access + refresh rotation with reuse detection, guest identity
foundations), initial migration, tenant-isolation tests, health endpoint.

**In scope (exact list, mirrors review §6):**

1. Tooling: `pyproject.toml` (FastAPI, SQLAlchemy 2 async, Alembic,
   Pydantic v2, pytest, ruff, mypy), dev compose (Postgres + Redis),
   `.env.example`, make targets.
2. `core/`: settings (production secret-guard), error envelope, request-id
   + logging, `TenantContext` middleware, `/healthz` (+ DB ping) and
   `/readyz`.
3. `db/`: async engine/session, `TenantRepository` base (mandatory
   org/store scoping, ADR-002).
4. Models + Alembic migration 0001: `organizations`, `stores`,
   `users`, `org_users`, `store_users`, `roles`, `permissions`,
   `role_permissions` (+ `store_settings` seed rows for created stores).
5. `identity`: login (argon2id), JWT access + **refresh rotation with
   reuse detection** (`refresh_tokens` chain), logout/revocation,
   **guest identity token mint** (store-scoped; no OTP — D-6);
   `rbac.has_permission` against the PERMISSIONS.md seed.
6. Tenant-isolation test suite v0: org A staff reading org B resources →
   404 + audit row, for every tenant-scoped endpoint that exists at M1.

**Explicitly out of scope for M1 (review §6):** product catalog, camera
implementation, live sessions, **any frontend implementation** (the approved
React+TS+Vite decision D-4 governs later phases' architecture only),
hardware integration — and also: no order/payment state machines, no
reservations (they arrive with Phase 2/5 models), no WebSocket gateway.

**Exit criteria (all automated):** compose up → `alembic upgrade head` →
uvicorn serves `/healthz` 200 + `/docs`; login/refresh/logout/reuse-detection/
guest-mint flows pass; permission seed == PERMISSIONS.md (parity test);
cross-tenant 404 suite green; ≥ 90% coverage on `identity/core/db`; mypy
--strict + ruff clean.

## Phase 1 — Foundation (remainder)

Full identity/tenancy/RBAC per REQUIREMENTS §3.1–3.4: staff invitation and
management endpoints (store + org scope), store CRUD incl. **store_code
assignment (D-1)**, `store_settings`, role assignment with scope guards,
audit bootstrap, rate-limit middleware (BR-15), permission-matrix test
harness, soft-delete anonymization (BR-16).
**AC:** §3.1–3.4 suites green; org-manager multi-store read-only verified;
every endpoint shipped carries a matrix row (PERMISSIONS.md parity);
`store_code` immutable-unique tested.

## Phase 2 — Store Administration

Catalog (products/categories/inventory **+ reservation primitives:
reserve/release/expire/commit with configurable TTL** — D-5), payment
channel config, store settings surface, first frontend slice: **store-admin
app** (login, staff mgmt, catalog CRUD, stock view, settings) — the first
React+TS+Vite app per approved D-4.
**AC:** catalog + stock-adjust suites; **T-RES-01 concurrency: 20 parallel
checkouts for last 10 units ⇒ exactly 10 succeed** (STATE_MACHINES §5);
reservation-expiry sweep test incl. startup recovery; store-admin E2E happy
path.

## Phase 3 — Camera Simulation

`CameraProvider` + `SimulatedCameraProvider` (deterministic frames, preset
recall, move, **degraded-network emulation** — FR-MED-04), camera/preset
CRUD, provider contract suite, operator camera-control endpoints.
**AC:** contract suite green on simulator; preset recall < 200 ms simulated;
no credential field in any response schema (automated assertion); hardware
stub refuses-unconfigured; **simulated layer-switch test** (audio-only
fallback path) passes.

## Phase 4 — Live Shopping

Session lifecycle, public + 1:1, customer queue (single-slot constraint),
**WS gateway with first-message auth** (API §7.1), Redis seq/replay, session
tickets + media tokens (simulated path), operator workspace frontend +
shopper PWA v1 (storefront, join, watch, queue position).
**AC:** full workflow to *demonstration* on simulator; WS auth tests (no
token in URL — asserted by scanning request logs; wrong-audience closes;
ticket replay from another guest fails); reconnect-replay test; queue
concurrency test; 500-viewer public session on 2 replicas; **media-status
degraded/down events + catalog-continues test (NFR-03)**.

## Phase 5 — Cart & Orders

Pins → cart upsert (snapshots), qty changes, checkout → order + **D-1 order
code** (`ANG-<code>-YYMM-XXXX`) + reservations (wired to Phase 2 engine),
payment reference submission (P2), staff confirm/reject (P3/P6 — rejection
keeps order alive), postpaid acceptance + settlement (P4/O5/O9/O10),
cancellation rules, tracking + display status.
**AC:** prepaid + postpaid E2E (STATE_MACHINES §6.1/6.3 traces) green;
illegal-transition matrix 100%; rejection-then-resubmit scenario; order-code
concurrency test (parallel checkouts, unique codes, no gaps requirement
relaxed per BR-20); reservation TTL expiry → auto-cancel (O16) incl.
sweep-restart recovery; payment idempotency (double-confirm = one history
row).

## Phase 6 — Fulfillment

Picker dashboard frontend, picking tasks/items, claim/tick/ready/dispatch/
complete, picker WS feed, staff + customer order notifications (incl.
guest recipients).
**AC:** double-claim prevention; tablet-viewport E2E; customer sees each
status change ≤ 2 s on 3G profile; postpaid settlement-at-handover verified
(payment `settled` + order `completed` in one transaction).

## Phase 7 — SaaS Administration

Plans, subscription lifecycle + suspension cascades (incl. guest identity +
WS revocation), usage counters (**incl. media minutes** — FR-MED-06), limit
enforcement at exact boundaries, analytics dashboards, platform-admin
frontend.
**AC:** boundary tests (402 at the cap); suspension cascade suite (staff
read-only, customers keep tracking, live sockets closed); analytics
reconcile vs SQL truth.

## Phase 8 — Production Readiness

Security review (ZAP baseline, dependency audit, secrets scan, tenant
re-audit, RLS defense-in-depth), performance baselines (k6 vs NFR-01/02),
backup/restore drill (PITR evidence), deployment config (**provider-neutral
per NFR-13**; D-3 decision consumed here), monitoring/alerting, runbooks,
SMS/email provider decision (D-6 hook), **D-2 live pilot: 1–2 stores on real
cameras behind the frozen provider interface**, PDPA legal sign-off items
(PRIVACY_COMPLIANCE §5 timeline).
**AC:** ZAP zero medium+; k6 targets met with ≥ 25% margin; restore drill
timed; staging serves the full demo; D-2/D-3 decisions recorded as new ADRs
by the Project Owner.

## Delivery status & Stage mapping (updated 2026-12-21)

The partnership strategy (China–Tanzania–East Africa corridor) is mapped to the phase plan.
See `docs/PARTNERSHIP_ARCHITECTURE.md` and `docs/stage-2/DEVICE_PROVISIONING_PROPOSAL.md`.

| Stage | Scope | Maps to | Status |
| --- | --- | --- | --- |
| Stage 1A | Store CRUD, `store_code` (D-1), slug validation/conflict, list, soft-delete, audit | Phase 1 | Delivered — T-S1-01..17 |
| Stage 1B | Staff invitations (create/list/revoke/accept; hashed token, 72h expiry, single-use) | Phase 1 | Delivered — T-S1B-01..10 |
| Stage 1C | Role assignment endpoints + scope enforcement (org vs store roles) | Phase 1 | Next |
| Stage 2 preview | HardwareAsset registry (model, migrations 0005/0006), CRUD + deploy/return/retire/pair, financing fields, `hardware:manage` | Phase 2 | Delivered — T-HW-01..10 |
| Stage 2 | Catalog, inventory, reservations, payment channel config, store-admin app | Phase 2 | Planned |
| Stage 3 | `HardwareCameraProvider` for partner cameras (blocked by D-2), QR pairing | Phase 3 | Planned |
| Stage 5 | Per-country payment channel config (wiring) | Phase 5 | Planned |
| Stage 7 | Partner/reseller RBAC tier (`partner_admin`, `partner_support`) | Phase 7 | Planned |
| Stage 8 | Multi-entity billing, partner API, warranty RMA | Phase 8 | Planned |

### Phase 2 scope additions (partnership strategy)

- **HardwareAsset registry** — `hardware_assets` table:
  `serial_number` (unique), `model`, `manufacturer`, `organization_id`, `store_id`,
  `camera_id` (nullable FK to cameras), `purchased_at`, `cost_cents`, `currency`,
  `warranty_expires_at`, `status` (`in_stock`/`in_transit`/`deployed`/`returned`/`retired`),
  financing fields (`financed_to_store_id`, `financed_amount_cents`, `financed_until`,
  `financing_terms` JSONB), `notes`, `created_at`, `updated_at`, `deleted_at`.
  Delivered as Stage 2 preview (migrations 0005, 0006; T-HW-01..10).
- **Device provisioning** — asset `deploy` / `return` / `retire` / `pair` endpoints;
  pairing links `HardwareAsset.camera_id` ↔ `Camera.store_id`. Manual pairing in Stage 2;
  QR pairing optional in Stage 3. See `docs/stage-2/DEVICE_PROVISIONING_PROPOSAL.md`.
- **Per-country payment channel config** — country config (currency, locale,
  `payment_channels[]`) consumed by `StoreSetting`; Tanzania: Lipa Namba / bank / PoD / PoP.

### Phase 3 scope additions

- `HardwareCameraProvider` implementation for partner cameras — **blocked by D-2 (media provider)**.
- QR pairing — optional, only if pilot shows manual pairing pain.

### Open decisions with deadline

- **D-2** (media provider) — before term sheet.
- **D-3** (hosting / data residency) — before term sheet.

## Dependency order & parallelism

```
M1 → P1 → P2 → P3 → P4 → P5 → P6 → P7 → P8
           └── frontend slices trail their backend phase by ≤ 1 phase
D-2 decision: after P4 pilot metrics (media adapter A/B) — before P8 hardware pilot
D-3 decision: after PDPA legal review + D-2 shortlist — before P8 deployment config
```

## Definition of done (every phase — unchanged)

1. All phase ACs pass in CI (fresh DB, `alembic upgrade head`).
2. No FR of that phase without a linked test (TRACEABILITY.md report).
3. CHANGELOG + 7-point phase report published.
4. Documents updated where reality diverged (ADR added if a decision changed).
5. No open security blockers.
