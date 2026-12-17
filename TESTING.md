# TESTING.md — ANGAZA Test Strategy

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §4.5, §4.6**

## 1. Principles

1. **The workflow is the contract.** The end-to-end journey (See Shelf →
   Request Assistance → Camera Navigation → Demonstration → Pin → Cart →
   Order → Payment Submitted → Confirmed → Picking → Completed) must be
   covered by an automated integration test running with no physical
   cameras, no real payment rails, no SMS gateways.
2. **Module boundaries are tested, not assumed.** Tests target service
   interfaces, never another module's internals.
3. **Tenant isolation is a security test, not a feature.** Cross-tenant
   attempts are probed through REST, WebSockets **and indirect
   relationships** (review §4.3), for every tenant-owned resource.
4. **Simulated parity.** `SimulatedCameraProvider` and `HardwareCameraProvider`
   pass the same provider contract suite; the media simulator must emulate
   degraded networks, not just happy paths (review §4.7).
5. **State machines are matrices.** Order/payment transitions are tested as
   exhaustive matrices against `STATE_MACHINES.md` — the document and the
   code share one truth table in CI.

## 2. Test pyramid

| Layer | Tooling | Scope | Speed | Target share |
| --- | --- | --- | --- | --- |
| Unit | pytest (no DB) | state machines, reservation arithmetic, order-code generator, permission checks, validators | ms | ~65% |
| Integration | pytest-asyncio + ephemeral Postgres (template DB, per-test rollback) | repositories, services, API, auth, tenancy, migrations up/down | s | ~30% |
| Contract | pytest | camera/media provider contract, WS event schemas, OpenAPI ↔ api-client, **PERMISSIONS.md parity** | s | incl. above |
| E2E | Playwright | shopper↔operator live session over simulated feeds, degraded-network profiles | s–min | ~5% |

Coverage gates: **≥ 90% on `modules/**/services` and `core`**, ≥ 80% overall,
CI-enforced. A state machine with uncovered branches is a defect regardless
of percentage.

## 3. Critical suites

### 3.1 Auth & identity (rev: IDENTITY_DESIGN.md)
- Password hashing round-trip; identical error/timing for unknown-user vs
  wrong-password.
- Access tokens: expiry, audience, wrong-signature rejection.
- **Refresh rotation:** use → old invalid; **reuse detection:** replaying a
  rotated token revokes the whole chain, logs `auth.refresh_reuse_detected`,
  returns 401 `AUTH_REUSE_DETECTED`.
- Cookie attributes on every auth response: `HttpOnly; Secure;
  SameSite=Strict`, path `/api/v1/auth` (assert exact attributes).
- Guest identity token: store-scoped; replay on another store → 404;
  rolling TTL refresh; revocation (store suspension) propagates.
- Session tickets: one active per (session, guest); expired ticket cannot
  mint media tokens; no OTP anywhere (D-6) — an attempted OTP field is
  rejected by schema validation.

### 3.2 Tenant isolation (rev: REST + WS + indirect — review §4.3)
- For **every** tenant-owned endpoint: org-A caller vs org-B resource → 404
  + audit row (auto-generated probes from the route table).
- Repository-level: unscoped reads impossible to construct (test asserts
  repository constructors reject missing TenantContext).
- **Composite-FK probes (indirect):** attempt to insert order_items pointing
  at another store's product, payments via another store's channel,
  picking_tasks for another store's order, cart_items for another store's
  product — all rejected by the database (integrity error asserted, not
  404s: these are impossible-by-constraint tests).
- **WebSocket probes:** wrong-store subscription frames → close 4403;
  session ticket from store A on store B's session → close 4403; replay
  buffer access with another guest's ticket → 4403.
- Guests: all of the above for guest tokens (guest of store A cannot read
  store B sessions/products/orders).

### 3.3 Order state machine (rev: STATE_MACHINES.md §2)
- Full legal matrix: every O1–O16 transition succeeds with expected side
  effects (history row, audit, events).
- Full illegal matrix: every non-listed pair rejected with 409
  `ORDER_INVALID_TRANSITION` (enumerated pairs, 100% coverage).
- `order_status_history` grows exactly once per transition; append-only.
- Cancellation rights per §2.2 (customer/staff/system rows).
- **Order codes (D-1):** format `ANG-<store_code>-YYMM-XXXX`; concurrent
  checkouts produce unique codes (constraint + retry loop);
  `customer_phone_verified` defaults false; code contains no tenant info
  beyond the public store code.

### 3.4 Payment flows (rev: STATE_MACHINES.md §3)
- Prepaid: submit (P2) → staff confirm (P3) → stock commit — one
  transaction; **confirmation idempotent** (double call ⇒ 200, one
  history row).
- **Rejection keeps the order alive (P6):** after reject, order is still
  `pending_payment`, re-submission works (within attempts/rate limits),
  and the customer got `order.display_status_changed` =
  `PAYMENT_REJECTED_RESUBMIT`.
- **One live attempt:** second submit while first is `submitted` → 409
  `PAYMENT_ATTEMPT_PENDING`.
- Postpaid: auto-accept path (setting off) and staff-accept path (setting
  on, default); **settlement exactly at handover**: `complete` produces
  payment `settled` + order `completed` atomically (O9/O10/P4).
- Cancel-with-live-attempt voids the attempt (P5) and releases the
  reservation.
- Audit rows for every payment action with actor identity.

### 3.5 Live shopping, queue & WebSocket protocol
- Session lifecycle; queue FIFO fairness; single active slot (partial
  unique); no-show expiry; invite races (20 threads ⇒ one active slot).
- WS: first-message auth (unauthenticated socket times out in 10 s);
  `auth.ok` resume_from behavior; seq monotonicity; bounded replay;
  `state.resync` beyond bound; heartbeats.
- **Auth hygiene:** a proxy-log capture test asserts **no token ever
  appears in any request URL** (scan access logs during the suite).
- Revocation: logout/suspension closes live sockets with `auth.revoked`
  frame (both same-replica and cross-replica via Redis ctl channels).
- Pins: idempotent pin (unique constraint); pin → cart upsert with
  snapshot; operator qty-adjust event.

### 3.6 Camera & media resilience (rev: review §4.7)
- Provider contract suite on `SimulatedCameraProvider` (capabilities,
  preset recall, move, health, failure modes).
- **Adaptive-bitrate emulation:** simulated bandwidth profiles trigger
  layer switch and audio-only fallback; `media.status` events emitted
  (`degraded`, `down`).
- **Catalog continuity (NFR-03):** with media forced down, browse/cart/
  checkout/tracking still pass E2E.
- Outage recovery: `rejoin` re-issues ticket + token; transient outage does
  not destroy the shopping session.
- Usage metering: participant-minutes recorded per media session; per-store
  aggregation matches test activity (FR-MED-06).
- Stream-token scoping: token bound to session+camera, rejected after
  session end/suspension; **no credential field in any response schema**
  (automated schema assertion).

### 3.7 RBAC & permission matrix
- Declarative matrix test from `PERMISSIONS.md`: role × endpoint → expected
  outcome (200/401/403/404); CI fails if an endpoint lacks a matrix row.
- Org-manager read-only across stores; role-scope guards (store admin
  cannot grant org roles); operator assignment rule (`sessions:manage`
  only for own sessions unless store_admin).

### 3.8 Subscriptions & limits
- Boundary tests: store N+1 → 402 at the cap; suspension cascade
  (staff read-only, guest identities revoked, live sockets closed, customer
  tracking intact).

### 3.9 Inventory & reservations (new — review §4.6, D-5)
- **T-RES-01 (mandatory acceptance):** 20 concurrent checkouts for the
  last 10 units ⇒ exactly 10 succeed, 10 × `STOCK_INSUFFICIENT`,
  `reserved = 10`, zero oversell.
- Lifecycle matrix: reserve → lock (postpaid accept) → commit (prepaid
  confirm / postpaid complete) → release (cancel) → expire (sweep);
  idempotent re-runs of every operation (guarded status updates).
- TTL configurability: `store_settings.reservation_ttl_minutes` honored
  (test with a short TTL); **no hardcoded TTL path**.
- **Recovery:** expire sweep resumes after simulated restart (startup run);
  interrupted transaction leaves no reservation (DB rollback) and no order.
- Expired reservation auto-cancels the order (O16) + notifies customer.
- `inventory_adjustments` ledger rows written for commits/restocks/manuals.

## 4. Test data & environments

Unchanged: factories (tenant-A/tenant-B pairs), faker with fixed seed,
template DB per CI job, migration up/down per PR, deterministic simulator
cams/presets. Add: bandwidth-profile fixtures (normal / congested / outage)
for §3.6.

## 5. Security & performance testing

- Security (Phase 8 gate): dependency audit, secrets scan, ZAP baseline,
  tenant suites, rate-limit verification (429 + headers), WS auth hygiene.
- Performance (Phase 8 gate): k6 — 500-viewer public session, 50
  concurrent 1:1 sessions per node, 100 orders/min checkout; baselines
  recorded; > 25% regression blocks release.
- Chaos-lite: Postgres restart, Redis loss, **media outage** → degraded
  modes, no crashes; WS reconnect works.

## 6. CI gates (per PR)

1. Lint/format (ruff, mypy --strict modules, eslint, prettier).
2. Unit + integration suites; coverage floors.
3. **Permission-matrix test + PERMISSIONS.md parity.**
4. **State-machine matrix tests (order + payment + reservation).**
5. Migration up/down; OpenAPI diff gate.
6. Traceability report: every FR of completed phases maps to ≥ 1 green test
   (TRACEABILITY.md generated in CI).

## 7. Manual pre-release checklist

Unchanged from v0.1.0 (full simulated journey; Swahili + English; low-end
Android on 3G; operator desktop + picker tablet), plus: force a media
outage mid-session and verify the customer can still check out; verify
unverified-phone badge shows on staff order views (D-6).
