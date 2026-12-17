# ARCHITECTURE.md — ANGAZA Software Architecture Document

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §4.5, §4.7, D-2, D-3**

## 1. Architectural drivers (summary)

From `REQUIREMENTS.md`: strict multi-tenant isolation (BR-01…BR-05,
composite-FK enforced — DATABASE_SCHEMA §1), the full workflow executable
**without hardware** (NFR-08), money never flowing through Angaza (BR-13),
real-time events over flaky mobile networks (NFR-07), low-bandwidth
adaptive media (FR-MED-04…09), **hosting portability** (NFR-13, D-3 open),
and a **provider-replaceable media layer** (D-2 open). The modular-monolith
choice (ADR-001) and the approved stack (FastAPI/Postgres/SQLAlchemy async/
React+TS+Vite) are confirmed by the review.

## 2. System context (C4 L1)

```
                 ┌──────────────┐        ┌───────────────────┐
   Shopper ──────▶              │        │  Store's payment   │
 (guest on mobile │   ANGAZA     │ store  │  channels (Lipa   │
  PWA, no OTP)    │    SaaS      │ staff  │  Namba/bank/cash  │
                 │   Platform    │◀──────▶│  — external)     │
   Store staff ──▶              │        └───────────────────┘
 (operator/picker│              │
  /admin, web)   │              │        ┌───────────────────┐
                 │              │◀──────▶│ Media layer (SFU)  │
   Platform ─────▶              │        │ vendor UNDECIDED   │
   admin (Angaza) └──────────────┘        │ (D-2 open)        │
                                          └───────────────────┘
```

Payment rails stay outside Angaza. The media layer is behind the
`MediaProvider` interface; the vendor comparison is delivered
(`MEDIA_PROVIDER_COMPARISON.md`) but **no selection is made** (D-2).

## 3. Containers (C4 L2)

```
┌────────────────────── angaza-backend (FastAPI modular monolith) ───────────────────────┐
│ REST /api/v1 · WS /ws/{customer,operator,picker,admin} (first-message auth) · /docs     │
│ ┌────────┐┌────────┐┌────────┐┌─────────┐┌────────┐┌──────────────┐┌────────────────┐  │
│ │identity││tenancy ││ rbac   ││ catalog ││cameras ││ liveshopping ││ shopping/cart  │  │
│ └────────┘└────────┘└────────┘└─────────┘└────────┘└──────────────┘└────────────────┘  │
│ ┌────────┐┌────────┐┌────────────┐┌──────┐┌───────┐┌──────────────┐┌────────────────┐  │
│ │ orders ││payments││fulfillment ││ media ││ audit ││notifications ││ subscriptions  │  │
│ └────────┘└────────┘└────────────┘└──────┘└───────┘└──────────────┘└────────────────┘  │
│ core: config · TenantContext · errors · event bus · rate limits · security · clock      │
└──────────┬──────────────────────────┬──────────────────────┬──────────────────────────┘
     async SQL (SQLAlchemy 2.0)      Redis pub/sub +         MediaProvider adapter
           │                          replay + rate limit          │ (interface)
   ┌───────▼────────┐           ┌──────▼──────┐          ┌──────▼───────────────┐
   │ PostgreSQL 16 │           │   Redis 7   │          │ SFU (D-2 OPEN) or    │
   │ (composite FK │           │             │          │ SimulatedCamera      │
   │  tenancy)     │           └─────────────┘          │ provider (test path) │
   └───────────────┘                                     └──────────────────────┘
┌──────────────────── Frontend (pnpm monorepo — approved D-4) ──────────────────────────┐
│ shopper-pwa · operator-dashboard · picker-dashboard · store-admin · platform-admin     │
│ packages: api-client (OpenAPI-generated) · ui · shared (i18n, Money, permissions map) │
└────────────────────────────────────────────────────────────────────────────────────────┘
```

Stateless API replicas; Redis carries WS fan-out, event replay and rate
limits; Postgres is the source of truth with composite-FK tenant
consistency (DATABASE_SCHEMA §1); the media layer is reached only through
the adapter — **vendor-swappable by configuration** (D-2 requirement).

## 4. Module map and boundaries

The v0.1.0 module map stands (16 modules, layering `api → services →
repositories → models`, cross-module calls only via service facades,
import-linter in CI) with these v0.2.0 amendments:

| Module | Owns (tables) | v0.2.0 changes |
| --- | --- | --- |
| `identity` | users, refresh_tokens, guest_identities, guest_session_tickets | now owns the full token design (IDENTITY_DESIGN.md); issues tickets; no OTP (D-6) |
| `orders` | orders, order_items, order_status_history | order machine per STATE_MACHINES §2; owns the D-1 order-code sequence generator |
| `catalog` | categories, products, inventory, **stock_reservations, inventory_adjustments** | owns the reservation lifecycle engine (reserve/lock/commit/release/expire, sweeps) |
| `payments` | payment_channels, payments | payment machine per STATE_MACHINES §3; separate from order transitions |
| `media` | media_sessions | owns `MediaProvider` interface + `SimulatedCameraProvider` media path; adaptive-bitrate config; usage metering |
| `fulfillment` | picking_tasks, picking_items | transitions O6–O10 only |
| all others | unchanged | — |

**Dependency invariants** (unchanged): audit/notifications depend on nobody;
analytics read-only; orders orchestrates payments/catalog/notifications; no
module reads another's tables except analytics (documented, read-only).

## 5. Tenancy enforcement model

Unchanged from v0.1.0 §5 (TenantContext middleware, TenantRepository
mandatory scoping, 404-not-403, UUIDv7 external ids) **plus** the new
database-level guarantee: composite FKs make cross-store references
physically impossible for order→product, payment→channel, picking→order,
cart→product, reservation→product (DATABASE_SCHEMA §1, §5). Defense layers:
request scoping → repository scoping → composite FKs → (Phase 8) RLS.
UUIDs remain only an anti-enumeration measure, never isolation.

## 6. Real-time design

Unchanged (ADR-009: Redis pub/sub, monotonic `seq`, bounded replay,
`state.resync`) with two v0.2.0 changes: (1) **WS authentication is
first-message**, never query-string (IDENTITY_DESIGN §6, API §7.1) with
revocation frames and a cross-replica connection registry; (2) the event
catalog now includes `media.status`, `order.display_status_changed`,
`payment.*` and `auth.revoked` (API §7.3), each with an authorized recipient
set checked at delivery time.

## 7. Media architecture for low-bandwidth conditions (review §4.7)

**Principle: video is an enhancement, never a dependency.** The catalog,
cart, checkout and tracking surfaces are plain REST + WS-events and keep
working when video is entirely down (NFR-03).

```
store camera/simulator ──▶ MediaProvider (interface) ──▶ SFU room (vendor undecided, D-2 open)
                               │ simulcast config            │ adaptive layer selection
operator controls ────────────┤                        customer client
                               │                          ├─ video (SVC/simulcast layers)
media_sessions (authz, metering, revocation)              ├─ audio (mandatory fallback)
                                                          └─ data channel (pin/cart events)
```

1. **Adaptive bitrate (FR-MED-04):** operators/simulators publish 2–3
   simulcast layers; the SFU picks per-viewer based on bandwidth estimates.
   The **simulator emulates layer switching** so degraded-network behavior
   is testable (TESTING §3.10).
2. **Degraded modes (FR-MED-05):** sustained congestion → audio-only;
   outage → `media.status: down` event + catalog fallback banner; recovery
   → client `rejoin` endpoint re-issues session ticket + media token
   (media_sessions are not destroyed by transient outages).
3. **Audio permissions (FR-MED-07):** store mic muted per session by
   operator; customer audio only in 1:1 active slots; public sessions
   customer-audio-off (abuse control).
4. **Authorization & termination (FR-MED-08):** tokens bound to
   (session, camera), revoked at session end/force-end/suspension;
   ticket TTL ~10 min; the operator can end any stream instantly.
5. **Usage measurement (FR-MED-06):** participant-minutes per media
   session, aggregated per store — feeds subscriptions and the D-2 cost
   model; `provider` is an abstract label in the schema, so vendor choice
   never touches the data model.
6. **Provider independence (FR-MED-09):** everything above is specified
   against the interface; `SimulatedCameraProvider` implements it for the
   entire MVP test path; whichever SFU wins D-2 arrives as an adapter +
   config. The comparison (cost, latency, reliability, security,
   recording, regions, ops complexity, lock-in) is in
   `MEDIA_PROVIDER_COMPARISON.md` — **decision open**.

## 8. Security architecture

The v0.1.0 §7 table stands, amended per review §4.5:

| Control | v0.2.0 implementation |
| --- | --- |
| Authentication | argon2id; 15-min staff access tokens; **rotating refresh tokens with reuse detection** (HttpOnly/Secure/SameSite=Strict cookie, path-scoped); guest identity tokens store-scoped, rolling TTL; session tickets per live session (IDENTITY_DESIGN §3–4) |
| WebSocket auth | first-message auth; no tokens in URLs; server-derived tenant-scoped subscriptions; revocation frames; cross-replica connection registry (§6) |
| CSRF | refresh/logout cookie is SameSite=Strict + custom-header requirement (`X-Requested-With`) on the two cookie endpoints; no state-changing endpoint accepts cookie auth alone |
| Authorization | permission catalog single-sourced in PERMISSIONS.md; per-endpoint audience; org-scope read rules for org managers |
| Tenant isolation | scoping + composite FKs + 404 + audit probes; RLS defense-in-depth in Phase 8 |
| Rate limiting | BR-15/API §4 incl. WS frame limits |
| Secrets / errors / audit / transport / backups | unchanged from v0.1.0 §7 (env/Docker secrets, RFC-7807-style envelope with request ids, append-only audit, TLS+HSTS, WAL/PITR RPO ≤ 15 min) |

## 9. Deployment view & hosting portability (D-3 open)

**No hosting provider or region is selected** (D-3). The architecture
constrains the future choice rather than making it:

- **Portability rules (NFR-13):** request path uses only Postgres, Redis,
  object storage behind an S3-compatible interface, and the media adapter;
  no proprietary queues/service meshes; Docker images run on any mainstream
  host; migrations are provider-agnostic SQL.
- **Reference topology (any provider):** nginx/TLS edge → 2× API replicas
  → Postgres (managed or self-hosted with backup sidecar) → Redis → static
  frontend bundles (CDN or same nginx) → SFU (vendor-managed or
  co-deployed, per D-2).
- **Decision inputs** (latency to TZ, cost, availability/DR, residency,
  PDPA cross-border, ops, scaling) are prepared in
  `HOSTING_RESIDENCY_COMPARISON.md`; the Project Owner decides.

## 10. Repository structure

Unchanged from v0.1.0 §9 plus new documents at the root:
`STATE_MACHINES.md`, `IDENTITY_DESIGN.md`, `PERMISSIONS.md`,
`TRACEABILITY.md`, `PRIVACY_COMPLIANCE.md`,
`MEDIA_PROVIDER_COMPARISON.md`, `HOSTING_RESIDENCY_COMPARISON.md`,
`REVIEW_RESPONSE.md` (see README index).

## 11. Evolution path

Unchanged (media → standalone service when self-hosting at scale; analytics
→ event pipeline; hardware → on-prem bridge container; notifications →
SMS/email providers; internationalization via org currency/timezone +
channel rows). Added: **D-2/D-3 adapters** mean the SFU and the host are
replaceable seams — vendor changes are configuration + adapter code, not
architecture.
