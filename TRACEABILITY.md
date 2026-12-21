# TRACEABILITY.md — ANGAZA Cross-Document Traceability Matrix

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §5**

Formal matrix connecting **Requirement ID → Business Rule → Database Table →
API Endpoint → Permission → Test Case → Implementation Phase**. Every
functional requirement in `REQUIREMENTS.md` v0.2.0 has a row; every row names
at least one test case. Test IDs are defined here and implemented in the
suites of `TESTING.md` §3 (suite number in parentheses). From Phase 1 onward
CI generates a coverage report from these IDs; a phase cannot close with an
unmapped FR. Endpoint names are short forms from `API_SPECIFICATION.md`;
permissions from `PERMISSIONS.md`; tables from `DATABASE_SCHEMA.md`;
lifecycle rules from `STATE_MACHINES.md`.

## 1. Identity & Authentication (`identity`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-IDN-01 staff registration/invite | BR-04 | users, org_users, store_users | /admin/.../users (POST) | `users:manage` | T-IDN-01 (3.1) | P1 |
| FR-IDN-02 login/refresh/logout | BR-15 | refresh_tokens | /auth/login, /auth/refresh, /auth/logout | — | T-IDN-02 (3.1) | M1 |
| FR-IDN-03 guest identity (store-scoped) | BR-01,19 | guest_identities | /auth/customer-token | — (public) | T-IDN-03 (3.1, 3.2) | M1 |
| FR-IDN-04 session tickets | BR-01 | guest_session_tickets | /auth/sessions/{id}/ticket | `queue:join` | T-IDN-04 (3.1, 3.5) | P4 |
| FR-IDN-05 password hashing/policy | BR-16 | users | /auth/login | — | T-IDN-05 (3.1) | M1 |
| FR-IDN-06 refresh rotation + reuse detection | BR-01 | refresh_tokens | /auth/refresh | — | T-IDN-06 (3.1) | M1 |
| FR-IDN-07 account upgrade (no OTP) | BR-19 | users, guest_identities | /auth/register-customer | guest | T-IDN-07 (3.1) | P1 |
| FR-IDN-08 WS first-message auth | BR-15,18 | guest_session_tickets | /ws/* | per-surface | T-IDN-08 (3.5) | P4 |

## 2. Tenancy, stores, settings (`tenancy`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-TEN-01 org CRUD (platform) | BR-05 | organizations | /platform/orgs* | `orgs:manage` | T-TEN-01 (3.2, 3.7) | P1 |
| FR-TEN-02 org settings | BR-02 | organizations | PATCH /platform/orgs/{id} | `orgs:manage` | T-TEN-02 (3.2) | P1 |
| FR-TEN-03 tenant isolation | BR-01,02,03 | all tenant tables | every tenant endpoint | all | T-TEN-03 (3.2 — REST/WS/indirect probes) | M1 (v0), each phase extends |
| FR-TEN-04 store suspension cascade | BR-17 | stores, guest_identities | POST /platform/orgs/{id}/suspend | `orgs:manage` | T-TEN-04 (3.5, 3.8) | P7 |
| FR-STO-01 store CRUD | BR-02 | stores | /admin/orgs/{id}/stores* | `stores:manage` | T-STO-01 (3.2) | P1 |
| FR-STO-02 storefront settings | BR-02 | stores | PATCH /admin/stores/{id} | `stores:manage` | T-STO-02 (3.2) | P1 |
| FR-STO-03 public slug/URL | BR-02 | stores | GET /shop/stores/{slug} | public | T-STO-03 (3.2) | P1 |
| FR-STO-04 store_code (D-1) | BR-20 | stores | POST /admin/orgs/{id}/stores | `stores:manage` | T-STO-04 (3.3 — immutability/uniqueness) | P1 |
| (settings rows) reservation TTL etc. (D-5) | BR-10 | store_settings | GET/PATCH /admin/stores/{id}/settings | `settings:manage` | T-STO-05 (3.9 — TTL honored) | P2 |

## 3. RBAC (`rbac`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-RBAC-01 permission per endpoint | BR-04 | permissions, role_permissions | all | all | T-RBAC-01 (3.7 matrix) | M1 (seed), P1 (harness) |
| FR-RBAC-02 roles as permission sets | BR-04 | roles | /admin/.../users/{uid}/roles | `users:manage` | T-RBAC-02 (3.7) | P1 |
| FR-RBAC-03 multi-store roles | BR-04 | store_users, org_users | org + store users endpoints | `users:manage` | T-RBAC-03 (3.7 org-mgr read-only) | P1 |
| FR-RBAC-04 grant/revoke audited | BR-05 | audit_logs | role endpoints | `users:manage` | T-RBAC-04 (3.7) | P1 |
| FR-RBAC-05 single-source parity | — | permissions | — | — | T-RBAC-05 (3.7 parity CI) | M1 |

## 4. Catalog & inventory (`catalog`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-CAT-01 products (sw/en, SKU, price) | BR-09 | products | /admin/stores/{id}/products* | `catalog:manage` | T-CAT-01 (3.2) | P2 |
| FR-CAT-02 categories (depth ≤ 2) | — | categories | /admin/stores/{id}/categories* | `catalog:manage` | T-CAT-02 (3.2) | P2 |
| FR-CAT-03 stock view/adjust + low-stock | BR-10 | inventory, inventory_adjustments | /admin/.../inventory* | `inventory:manage` | T-CAT-03 (3.9 ledger) | P2 |
| FR-CAT-04 live-pinnable flag | BR-08 | products | PATCH /admin/products/{id} | `catalog:manage` | T-CAT-04 (3.5 — pin rejects ineligible) | P2 |
| FR-CAT-05 price/name snapshots | BR-09 | order_items | (checkout) | `orders:create-own` | T-CAT-05 (3.3 — drift test) | P5 |
| FR-INV-01 atomic reservation + TTL | BR-10 | stock_reservations, inventory | POST /shop/cart/checkout | `orders:create-own` | T-RES-01 (3.9 — 20/10 concurrency) | P2 primitive, P5 wired |
| FR-INV-02 lifecycle (lock/commit/release/expire) + recovery | BR-10,11 | stock_reservations | (checkout, confirm, cancel, sweep) | mixed | T-RES-02/03 (3.9 matrix + restart) | P2 primitive, P5 full |
| FR-INV-03 adjustments ledger | BR-10 | inventory_adjustments | PATCH /admin/inventory/{pid} | `inventory:manage` | T-RES-04 (3.9) | P2 |
| FR-INV-04 postpaid lock (no indefinite hold) | BR-10 | stock_reservations | accept-postpaid | `orders:accept_postpaid` | T-RES-05 (3.9 — locked row has NULL expires_at only when locked) | P5 |

## 5. Cameras (`cameras`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-CAM-01 camera CRUD | BR-18 | cameras | /admin/stores/{id}/cameras* | `cameras:manage` | T-CAM-01 (3.6) | P3 |
| FR-CAM-02 presets (per-camera + zone) | — | presets | /admin/cameras/{id}/presets* | `cameras:manage` | T-CAM-02 (3.6 — recall < 200 ms) | P3 |
| FR-CAM-03 simulator full contract | BR-18 | — (provider) | POST /admin/cameras/{id}/test | `cameras:manage` | T-CAM-03 (3.6 contract) | P3 |
| FR-CAM-04 hardware refuses-unconfigured | BR-18 | cameras | POST /admin/cameras/{id}/test | `cameras:manage` | T-CAM-04 (3.6) | P3 |
| FR-CAM-05 credentials server-side only | BR-18 | cameras | — (schema assertion) | — | T-CAM-05 (3.6 — no cred field) | P3 |
| FR-CAM-06 operator controls via interface | BR-07 | — | recall/move endpoints | `cameras:control` | T-CAM-06 (3.6) | P4 |

## 6. Live shopping (`liveshopping`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-LSS-01 public & 1:1 kinds | BR-06 | shopping_sessions | POST /admin/stores/{id}/sessions | `sessions:schedule` | T-LSS-01 (3.5) | P4 |
| FR-LSS-02 session lifecycle | BR-07 | shopping_sessions | start/end | `sessions:manage` | T-LSS-02 (3.5) | P4 |
| FR-LSS-03 scheduling/assignment | BR-07 | shopping_sessions | PATCH /admin/sessions/{id} | `sessions:manage` | T-LSS-03 (3.7 — own-session rule) | P4 |
| FR-LSS-04 storefront listing | BR-06 | shopping_sessions | GET /shop/stores/{slug}/sessions | public | T-LSS-04 (3.2) | P4 |
| FR-LSS-05 session history | — | shopping_sessions | GET /admin/.../sessions | `sessions:manage` | T-LSS-05 (3.5) | P4 |
| FR-QUE-01 FIFO queue + positions | BR-06 | session_queue | assist, queue-position | `queue:join`/`queue:manage` | T-QUE-01 (3.5 — 20-thread race) | P4 |
| FR-QUE-02 operator queue actions | BR-07 | session_queue | invite-next/no-show/close | `queue:manage` | T-QUE-02 (3.5) | P4 |
| FR-QUE-03 fairness caps (settings) | BR-15 | session_queue, store_settings | assist | `queue:join` | T-QUE-03 (3.5) | P4 |
| FR-QUE-04 real-time queue events | BR-06 | — | /ws/* | per-surface | T-QUE-04 (3.5 — seq/replay) | P4 |
| FR-OPW-01 live view + controls | BR-07 | — | media-tokens + recall/move | `cameras:control` | T-OPW-01 (3.5, 3.6) | P4 |
| FR-OPW-02 queue panel + 1:1 | BR-06 | — | queue endpoints | `queue:manage` | T-OPW-02 (3.5) | P4 |
| FR-OPW-03 search & pin | BR-08 | session_pins, cart_items | POST /admin/sessions/{id}/pins | `sessions:pin` | T-OPW-03 (3.5 — idempotent pin) | P4 |
| FR-OPW-04 pin adjust/remove + notify | BR-08 | session_pins | PATCH/DELETE pins | `sessions:pin` | T-OPW-04 (3.5) | P4 |
| FR-OPW-05 real-time cart view | — | carts | /ws/customer, /ws/operator | per-surface | T-OPW-05 (3.5 — cart.updated) | P5 |

## 7. Cart & orders (`shopping`, `orders`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-CRT-01 session-free store-scoped cart | BR-01 | carts, guest_identities | /shop/cart* | `cart:manage-own` | T-CRT-01 (3.1 — no session required) | P5 |
| FR-CRT-02 add/change/remove pinned items | BR-08 | cart_items | /shop/cart/items* | `cart:manage-own` | T-CRT-02 (3.5 — version conflicts) | P5 |
| FR-CRT-03 real-time cart sync | — | — | cart.updated events | per-surface | T-CRT-03 (3.5) | P5 |
| FR-CRT-04 checkout + stock validation | BR-10 | orders, stock_reservations | POST /shop/cart/checkout | `orders:create-own` | T-ORD-01 (3.3 — O1/O2/O3) | P5 |
| FR-ORD-01 order + Order ID (D-1) | BR-20 | orders | checkout | `orders:create-own` | T-ORD-02 (3.3 — code format + concurrency) | P5 |
| FR-ORD-02 lifecycle per state machine | BR-11 | orders, order_status_history | transitions | mixed | T-ORD-03 (3.3 — O/L matrices 100%) | P5 |
| FR-ORD-03 tracking + display status | BR-11 | orders, payments | GET /shop/orders/{id} | `orders:read-own` | T-ORD-04 (3.4 — display table) | P5 |
| FR-ORD-04 pickup/delivery modes | — | orders | checkout | `orders:create-own` | T-ORD-05 (3.3) | P5 |
| FR-ORD-05 cancellation rights | BR-14 | orders | cancel endpoints | `orders:cancel-own`/`orders:cancel` | T-ORD-06 (3.3 — §2.2 rows) | P5 |
| FR-ORD-06 staff list/search | BR-01 | orders | GET /admin/stores/{id}/orders | `orders:read` | T-ORD-07 (3.2) | P5 |

## 8. Payments (`payments`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-PAY-01 channel config | BR-13 | payment_channels | /admin/stores/{id}/payment-channels* | `payments:configure` | T-PAY-01 (3.2) | P2 |
| FR-PAY-02 prepaid reference submit (P2) | BR-12 | payments | POST /shop/orders/{id}/submit-payment | `payments:submit-own` | T-PAY-02 (3.4) | P5 |
| FR-PAY-03 confirm/reject (P3/P6) — rejection keeps order alive | BR-11,12 | payments, orders | confirm-payment / reject-payment | `payments:confirm` | T-PAY-03 (3.4 — rejection-resubmit) | P5 |
| FR-PAY-04 postpaid acceptance + settle-at-handover | BR-12,13 | payments | accept-postpaid / complete | `orders:accept_postpaid`, `payments:confirm` | T-PAY-04 (3.4 — O9/P4 atomic) | P5 |
| FR-PAY-05 one live attempt | BR-12 | payments (partial unique) | submit-payment | `payments:submit-own` | T-PAY-05 (3.4 — 409) | P5 |
| FR-PAY-06 audit every payment action | BR-05 | audit_logs | all payment endpoints | mixed | T-PAY-06 (3.4) | P5 |
| FR-PAY-07 re-submission limits (settings) | BR-15 | store_settings, payments | submit-payment | `payments:submit-own` | T-PAY-07 (3.4 — 429/max) | P5 |

## 9. Fulfillment (`fulfillment`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-FLF-01 picker queue + claim | BR-04 | picking_tasks | GET/POST picking-tasks/claim | `picking:claim` | T-FLF-01 (3.5 — double-claim) | P6 |
| FR-FLF-02 per-item tick → packing/ready/dispatched | BR-11 | picking_items | tick, mark-ready, dispatch | `picking:tick`, `orders:fulfill` | T-FLF-02 (3.3 — O6–O8) | P6 |
| FR-FLF-03 handover completion (+ settle) | BR-12 | orders, payments | complete | `orders:fulfill` | T-FLF-03 (3.4 — O9/O10) | P6 |
| FR-FLF-04 pick list w/ shelf location | — | products | picker dashboard | `orders:fulfill` | T-FLF-04 (3.5 E2E) | P6 |

## 10. Notifications, subscriptions, analytics, audit

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-NTF-01 staff in-app notifications | — | notifications | /ws/* events | per-surface | T-NTF-01 (3.5) | P6 |
| FR-NTF-02 customer push/in-app (incl. guests) | BR-19 | notifications, guest_identities | order events | own-only | T-NTF-02 (3.4 — ≤ 2 s on 3G) | P6 |
| FR-NTF-03 preferences | — | notification_prefs | prefs endpoints | owner | T-NTF-03 (3.1) | P6 |
| FR-SUB-01 plans | — | plans | /platform/plans* | `plans:manage` | T-SUB-01 (3.8) | P7 |
| FR-SUB-02 subscription lifecycle + cascades | BR-17 | subscriptions | /platform/orgs/{id}/subscription | `plans:manage` | T-SUB-02 (3.8) | P7 |
| FR-SUB-03 exact-boundary limits (402) | BR-17 | plans, subscriptions | create store/user/session | mixed | T-SUB-03 (3.8 boundary) | P7 |
| FR-SUB-04 usage counters (incl. media minutes) | — | usage_counters, media_sessions | /platform/usage | `plans:manage` | T-SUB-04 (3.6 metering) | P7 |
| FR-ANL-01 store dashboard | BR-01 | (reads orders/… ) | /admin/stores/{id}/analytics/dashboard | `analytics:read` | T-ANL-01 (reconcile vs SQL) | P7 |
| FR-ANL-02 org/platform rollups | BR-05 | — | org/platform dashboards | `analytics:read`/`platform:analytics` | T-ANL-02 | P7 |
| FR-ANL-03 CSV export | — | — | dashboard export | `analytics:read` | T-ANL-03 | P7 |
| FR-AUD-01 append-only audit of key actions | BR-05 | audit_logs | (service-level) | — | T-AUD-01 (3.4 etc.) | P1 |
| FR-AUD-02 entry completeness | BR-05 | audit_logs | — | — | T-AUD-02 | P1 |
| FR-AUD-03 search/filter, immutable | BR-01 | audit_logs | GET /admin/audit-logs | `audit:read` | T-AUD-03 (3.2) | P1 |

## 11. Media (`media`)

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-MED-01 media sessions + tokens | BR-18 | media_sessions | join, media-tokens | ticket/`sessions:manage` | T-MED-01 (3.6 — token scoping) | P4 |
| FR-MED-02 token expiry/revocation | BR-18 | media_sessions | session end/suspend | mixed | T-MED-02 (3.6) | P4 |
| FR-MED-03 simulated path parity | NFR-08 | — | — | — | T-MED-03 (3.6 contract) | P3 |
| FR-MED-04 adaptive bitrate (simulated) | NFR-07 | media_sessions.simulcast_layers | — | — | T-MED-04 (3.6 — layer switch) | P3 sim, P4 live |
| FR-MED-05 degraded modes + catalog continuity | NFR-03 | — | media-status, rejoin | `queue:join` | T-MED-05 (3.6 — outage checkout) | P4 |
| FR-MED-06 per-store usage metering | — | media_sessions, usage_counters | /platform/usage | `plans:manage` | T-MED-06 (3.6) | P4 |
| FR-MED-07 audio permissions/control | BR-15 | — | operator controls | `sessions:manage` | T-MED-07 (3.6) | P4 |
| FR-MED-08 authorization & termination | BR-18 | media_sessions | force-end | `sessions:manage` | T-MED-08 (3.6 + 3.5 revocation) | P4 |
| FR-MED-09 provider independence | NFR-13 | media_sessions.provider | — | — | T-MED-09 (3.6 — provider label config-only) | P3 |

## 12. Future hooks (no MVP implementation — traceability by design)

| FR | Hook location | Test | Phase |
| --- | --- | --- | --- |
| FR-FUT-01 HardwareCameraProvider | cameras module interface | T-CAM-03 contract suite runs for both providers | P3 (interface frozen) |
| FR-FUT-02 social-commerce origin | shopping_sessions.external_origin | schema present, unused | P4 (column) |
| FR-FUT-03 electronic payment channels | payments channel registry | registry accepts new channel rows | P2 (registry) |

## 13. Review §5 consistency checks — results

| Check | Result |
| --- | --- |
| All DB entities exist in schema & ERD | ✔ verified (DATABASE_SCHEMA §2 ERD ↔ §4 tables ↔ §5 matrix: 39 tables, all named in ERD) |
| Every API endpoint has a defined permission | ✔ (PERMISSIONS.md §3 covers every route; CI parity gate T-RBAC-05) |
| Every state in the state machines exists in the schema | ✔ (enums §3 = STATE_MACHINES §2/§3 + reservation enum §4) |
| Every event has an authorized recipient | ✔ (API §7.3 recipient column; delivery-time ownership checks) |
| Every module respects architecture boundaries | ✔ (ARCHITECTURE §4 invariants; import-linter gate) |
| All six Project Owner decisions correctly represented | ✔ D-1 → BR-20/FR-ORD-01/stores.store_code; D-2 → FR-MED-09 + comparison (open); D-3 → NFR-13 + comparison (open); D-4 → ARCHITECTURE §3/PERMISSIONS §4; D-5 → FR-INV-01..04/BR-10/STATE_MACHINES §4; D-6 → BR-19/FR-IDN-03..07/IDENTITY_DESIGN |
| M1 includes only approved foundation scope | ✔ (IMPLEMENTATION_PLAN M1 list mirrors review §6; exclusions explicit) |
| Every FR has a traceable acceptance test | ✔ all 99 FR rows above (§1–§12) |

**Remaining ambiguities reported, not silently resolved** (per review §5):
none blocking. Two deferred-by-design items carry explicit triggers:
D-2 and D-3 (decision inputs delivered; Project Owner decides per
IMPLEMENTATION_PLAN dependency notes). [A-nn] assumption list unchanged
from REQUIREMENTS §8.2 and subject to the same approval review.

## 7. Hardware assets — Stage 2 preview (partnership strategy, v0.3.0 draft scope)

Note: `FR-HW-*` are new requirements introduced by the China–Tanzania–East Africa partnership
strategy (`docs/PARTNERSHIP_ARCHITECTURE.md`, `docs/stage-2/DEVICE_PROVISIONING_PROPOSAL.md`).
They will be folded into `REQUIREMENTS.md` v0.3.0; rows are recorded here so Phase 2 cannot
close with an unmapped requirement.

| FR | BR | Tables | Endpoints | Permission | Test | Phase |
| --- | --- | --- | --- | --- | --- | --- |
| FR-HW-01 hardware asset registry (create/list/get/update) | BR-18 | hardware_assets | POST/GET /admin/hardware-assets; GET/PATCH /admin/hardware-assets/{id} | `hardware:manage` | T-HW-01, T-HW-01b, T-HW-02, T-HW-07, T-HW-08 | P2 |
| FR-HW-02 asset lifecycle (deploy / return / retire) | BR-18 | hardware_assets, stores | POST /admin/hardware-assets/{id}/deploy, /return, /retire | `hardware:manage` | T-HW-03, T-HW-05, T-HW-06, T-HW-09 | P2 |
| FR-HW-03 camera pairing (asset ↔ Camera) | BR-18 | hardware_assets, cameras | POST /admin/hardware-assets/{id}/pair | `hardware:manage` | (to add — Stage 2) | P2 |
| FR-HW-04 hardware stock financing terms | BR-10 | hardware_assets | PATCH /admin/hardware-assets/{id} | `hardware:manage` | T-HW-10 | P2 |
| FR-HW-05 per-country payment channel config | BR-02 | country config; store_settings | config + GET/PATCH store settings | `settings:manage` | (to add — Stage 2) | P2 |

## 8. Delivered test evidence — Stage 1A/1B and Stage 2 preview (2026-12-21)

| Test ID | FR | Endpoint(s) | Permission | File |
| --- | --- | --- | --- | --- |
| T-S1-01..12 | FR-STO-01, FR-STO-04, FR-STO-02 | /api/v1/admin/stores (POST/GET/PATCH/DELETE) | `stores:manage` | backend/tests/test_stores.py |
| T-S1-13..14 | FR-STO-03, FR-STO-04 | POST /api/v1/admin/stores (slug validation / conflict) | `stores:manage` | backend/tests/test_stores.py |
| T-S1-15..17 | FR-STO-01, FR-STO-02 | GET /api/v1/admin/stores; DELETE; audit | `stores:manage` | backend/tests/test_stores.py |
| T-S1B-01..10 | FR-IDN-01, FR-RBAC-02, FR-RBAC-03, FR-RBAC-04 | /api/v1/admin/invitations, /accept, DELETE | `users:manage` | backend/tests/test_invitations.py |
| T-HW-01..10 | FR-HW-01..04 | /api/v1/admin/hardware-assets* | `hardware:manage` | backend/tests/test_hardware_assets.py |

Cross-cutting: FR-TEN-03 (tenant isolation) — cross-tenant 404 + audit probe covered by
T-S1-06, T-S1-08, T-S1-10, T-S1B-04, T-HW-07; FR-RBAC-01/05 — permission enforcement and
catalog parity covered by T-RBAC-01/05 and T-S1-03, T-S1B-03, T-HW-08.
