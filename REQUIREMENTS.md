# REQUIREMENTS.md — ANGAZA System Requirements Specification (SRS)

Version 0.2.0 · 2026-12-17 · Status: **Revised per independent technical review**

## 0. Sources & change control

**Source brief:** the master project instruction ("ANGAZA — See the Shelf.
Order Live."). **Review input:** the Project Owner's Independent Technical
Review & Documentation Revision Order (this revision's driving document) —
its §3 preliminary decisions D-1…D-6 are binding requirements herein, its
§4 mandatory corrections are implemented across the package, and its §9
authorization boundary is respected (media provider and hosting remain
**open decisions**; documentation only; no implementation).

Interpretation gaps in the brief remain marked **[A-nn]** (§8.2). External
grounding (verified Dec 2026): Tanzania **PDPA 2022** (pdpc.go.tz; DLA Piper
guide) — expanded into `PRIVACY_COMPLIANCE.md`; **Lipa Namba** as a
store-owned merchant payment address (CRDB merchant products) — an external
channel, never an Angaza money flow.

## 1. Product overview and scope

Angaza is a multi-tenant B2B2C Live-Commerce SaaS. Participating physical
stores expose their shelves over live video; customers request assistance,
watch product demonstrations, receive pinned products in a structured cart,
place orders with a unique human-readable Order ID, pay through the store's
existing channels, and track fulfillment.

**In scope (MVP):** everything needed for the full workflow with simulated
cameras: tenancy, identity, RBAC, catalog, camera simulation & presets, public
and 1:1 live shopping with queues, operator workspace, live cart & pinning,
orders, payment reference submit/confirm, picking & fulfillment,
notifications, subscriptions & limits, analytics, audit, media resilience.

**Out of scope (MVP):** escrow or any Angaza payment gateway (forbidden);
real hardware procurement (simulator first, provider abstraction from day
one); shipping/courier integrations; customer accounts with OTP (D-6: no
mandatory OTP); social-commerce features (hook only); final media-provider
and hosting selection (D-2/D-3 open — comparisons delivered, decisions
deferred); substitutions during picking (A-09).

**Initial market:** Tanzania — Swahili + English, TZS, EAT (UTC+3),
low-bandwidth mobile as the primary customer profile.

## 2. Personas & roles

Unchanged from v0.1.0 (customer/guest, operator, picker, store_admin,
org_manager, platform_admin) — with two clarifications from the review:

- **Guests are first-class shoppers** (D-6): browsing, public session
  viewing, 1:1 assistance requests, cart and order tracking require no
  account and no OTP; guest identity is store-scoped
  (IDENTITY_DESIGN.md), and an unverified phone number is never proof of
  identity (BR-19).
- **Roles are permission sets** defined once in `PERMISSIONS.md`;
  requirement text references that catalog rather than restating grants.

## 3. Functional requirements (by module)

Requirement IDs `FR-<module>-<nn>`; a requirement is "done" when its phase's
acceptance criteria in `IMPLEMENTATION_PLAN.md` pass and it maps to ≥ 1 test
(TESTING.md §6; TRACEABILITY.md).

### 3.1 Identity & Authentication (`identity`)

- **FR-IDN-01** — Email+password registration for staff users, invited by
  admins; platform_admin bootstraps the first org.
- **FR-IDN-02** — Login issues a 15-minute access token + rotating refresh
  token (HttpOnly cookie); logout revokes the chain
  (IDENTITY_DESIGN.md §4).
- **FR-IDN-03** — Guest identity: minted per store at storefront entry,
  rolling TTL, revocable; enables browse/cart/checkout/tracking across
  sessions (review §4.2 — no session binding for shopping basics).
- **FR-IDN-04** — Session tickets: short-lived, one active per (session,
  guest), required only for in-session actions (media, session WS events,
  being pinned, 1:1 invites) (IDENTITY_DESIGN.md §2).
- **FR-IDN-05** — Password hashing argon2id (bcrypt fallback); min 10 chars;
  no periodic rotation; identical error/timing for unknown-user vs
  wrong-password.
- **FR-IDN-06** — Refresh-token rotation with **reuse detection**: replaying
  a rotated/revoked token revokes the whole chain and is audit-logged.
- **FR-IDN-07** — Optional account upgrade (email or phone identifier,
  **unverified by default**); verification hooks reserved for post-MVP
  (`identity.verify_contact()` no-op seam) (D-6).
- **FR-IDN-08** — WebSocket authentication by first message; tokens never
  appear in URLs/query strings (review §4.5; API_SPECIFICATION.md §7.1).

### 3.2 Organizations & multi-tenancy (`tenancy`)

Unchanged from v0.1.0: FR-TEN-01…04 (org CRUD by platform, org settings,
strict server-side isolation, store suspension cascade). Suspension now also
**revokes guest identities and live WS connections** for that store
(FR-IDN-08/IDENTITY §6).

### 3.3 Stores & branches (`tenancy`)

- **FR-STO-01…03** — as v0.1.0 (CRUD, public storefront settings,
  platform-wide slug), plus: **FR-STO-04** — every store gets an immutable,
  human-readable `store_code` (e.g. `WAT`) used in Order IDs (**D-1**),
  unique platform-wide, assigned at creation.

### 3.4 RBAC (`rbac`)

- **FR-RBAC-01…04** — as v0.1.0 (permission-based endpoints, roles as
  permission sets, multi-store roles, audit every grant/revoke), now
  referencing the consolidated matrix: **FR-RBAC-05** — the permission
  catalog is single-sourced in `PERMISSIONS.md`; API, seeds, CI tests and
  frontend guards must match it (parity test mandatory).

### 3.5 Product catalog & inventory (`catalog`)

- **FR-CAT-01…05** — as v0.1.0 (products with sw/en names, SKU, categories
  depth ≤ 2, stock + low-stock alert, live-pinnable flag, price/name
  snapshots).
- **FR-INV-01 (new, D-5)** — Atomic stock reservation at checkout:
  conditional UPDATE prevents oversell; reservation rows carry
  configurable `expires_at` (store setting `reservation_ttl_minutes`,
  platform default 120 — **never hardcoded**).
- **FR-INV-02 (new)** — Reservation lifecycle: reserve → (lock on postpaid
  acceptance) → commit (prepaid confirmation / postpaid completion) →
  release (cancel) → expire (sweep). Idempotent operations; expiry sweep
  runs at least every 60 s and at service startup (recovery after
  interruption); expired reservations auto-cancel their order (O16).
- **FR-INV-03 (new)** — `inventory_adjustments` append-only ledger records
  every `on_hand` mutation with reason and actor.
- **FR-INV-04 (new)** — Postpaid orders reserve too (fulfillment needs held
  stock) but their reservation is **locked** (no expiry) once accepted —
  never held indefinitely without an order in an acceptable state.

### 3.6 Camera management & simulator (`cameras`)

Unchanged: FR-CAM-01…06 (camera CRUD per store, per-camera presets with
shelf-zone tags, `SimulatedCameraProvider` full contract, hardware stub
refuses-unconfigured, credentials server-side only, operator controls via
the provider interface).

### 3.7 Live shopping sessions (`liveshopping`)

Unchanged: FR-LSS-01…05 (public & 1:1 kinds, `SCHEDULED → LIVE → ENDED`
lifecycle, admin scheduling/operator start-stop, storefront listing, session
history).

### 3.8 Customer queue (`liveshopping`)

Unchanged: FR-QUE-01…04 (FIFO 1:1 queue, operator invite/skip/no-show/close,
fairness rules with configurable caps via `store_settings`, real-time
updates).

### 3.9 Operator workspace (`liveshopping` + `shopping`)

Unchanged: FR-OPW-01…05 (live camera view + controls, queue panel, product
search & pin with qty, pin adjustment before checkout with customer
notification, real-time cart view).

### 3.10 Live cart & product pinning (`shopping`)

- **FR-CRT-01…04** — as v0.1.0, with FR-CRT-01 revised: the cart belongs to
  the **store-scoped guest identity** and may exist with or without a live
  session (review §4.2); items carry price snapshots; checkout validates
  stock and triggers reservation (FR-INV-01).

### 3.11 Orders (`orders`)

- **FR-ORD-01** — Checkout creates an order with price/name snapshots and a
  unique **Order ID** per approved **D-1**: `ANG-<store_code>-YYMM-XXXX`
  (e.g. `ANG-WAT-2612-0147`); sequence per store per EAT day; uniqueness
  under concurrency by constraint + retry; UUID remains the internal PK;
  the code exposes no customer/tenant information beyond the public store
  code.
- **FR-ORD-02** — Order lifecycle per `STATE_MACHINES.md` §2 (the v0.1.0
  single mixed machine is superseded): every transition validated
  server-side and recorded with actor, timestamp, note.
- **FR-ORD-03** — Real-time tracking + customer-facing **display status**
  derived from order + latest payment (STATE_MACHINES §6).
- **FR-ORD-04** — Fulfillment modes `pickup`/`delivery` (manual address
  note; no courier integration).
- **FR-ORD-05** — Cancellation rights per STATE_MACHINES §2.2 (customer
  pre-confirmation; staff pre-dispatch; system on reservation expiry);
  restock on post-commit cancels; reason recorded.
- **FR-ORD-06** — Staff order list/search (`order_code`, phone, status,
  date), store-scoped.

### 3.12 Payment reference submission & verification (`payments`)

- **FR-PAY-01** — Store configures channels (`lipa_namba`, `bank_transfer`,
  `cash_on_delivery`, `cash_on_pickup`), displayed at checkout.
- **FR-PAY-02** — Prepaid: customer submits a reference (P2) → payment
  record `submitted`; **order remains `pending_payment`** (review §4.1 —
  submission is not an order state).
- **FR-PAY-03** — Staff with `payments:confirm` verify and confirm (P3) or
  reject with reason (P6). **Rejection never cancels or damages the
  order** — the customer may re-submit within attempt/rate limits while
  the reservation TTL governs the hold.
- **FR-PAY-04** — Postpaid: fulfillment may begin only after acceptance
  (auto at checkout if `postpaid_require_acceptance=false`; staff accept
  otherwise — default **true**); the payment record settles **exactly at
  handover** (P4, same transaction as completion, O9/O10).
- **FR-PAY-05** — One live payment attempt per order (partial unique
  index); a submitted attempt must be voided or resolved before another.
- **FR-PAY-06** — Every payment action audit-logged with actor identity.
- **FR-PAY-07** — Re-submission limits configurable per store (default 3)
  + rate limit 3/order/hour.

### 3.13 Picking & fulfillment (`fulfillment`)

Unchanged: FR-FLF-01…04 (picker queue + claim, per-item tick → packing →
ready/dispatched, handover completion — now specified exactly by
STATE_MACHINES O6–O10; pick list shows shelf location).

### 3.14 Notifications (`notifications`)

Unchanged: FR-NTF-01…03 (staff in-app WS notifications, customer PWA push +
in-app in Phase 6, prefs), with recipients including **guest identities**
(order events for guests).

### 3.15 Subscriptions & usage limits (`subscriptions`)

Unchanged: FR-SUB-01…04 (plans, lifecycle + suspension cascades, exact-boundary
402 enforcement, usage counters incl. **media minutes per store** — see
FR-MED-06).

### 3.16 Analytics & reporting (`analytics`)

Unchanged: FR-ANL-01…03 (store/org/platform dashboards, CSV export), plus
media-usage metrics surfaced (FR-MED-06).

### 3.17 Audit logs (`audit`)

Unchanged: FR-AUD-01…03 (append-only, actor/tenant/action/diff, search,
immutable), now also recording reservation expiry auto-cancels, payment
rejections with reasons, and token-reuse detections.

### 3.18 Media & live video resilience (`media`) — expanded per review §4.7

- **FR-MED-01…03** — as v0.1.0 (media sessions bound to shopping session +
  camera; short-lived single-session tokens; simulated path contract-equal
  to the future hardware path).
- **FR-MED-04 (new)** — Adaptive bitrate: simulcast layers configured per
  media session; clients receive the best layer their bandwidth sustains;
  the **simulator must emulate layer switching** (simulated degraded
  networks in tests).
- **FR-MED-05 (new)** — Degraded modes: automatic audio-only fallback on
  sustained poor bandwidth; catalog browsing + ordering remain fully
  functional when video is down (NFR-03); `media.status` events tell
  clients the mode; rejoin endpoints re-issue tickets/tokens after outages.
- **FR-MED-06 (new)** — Per-store media usage measurement (participant
  minutes, sessions, minutes billed) recorded on `media_sessions` and
  surfaced in usage counters/analytics — pricing depends on it and D-2 is
  open.
- **FR-MED-07 (new)** — Operator audio control: per-session mute of the
  store microphone; customer audio (1:1) requires an active slot;
  public sessions are customer-audio-off by default (abuse protection).
- **FR-MED-08 (new)** — Media session authorization & termination: tokens
  bound to one session + camera, revoked at session end, operator
  force-end, store suspension; temporary outages do not kill the shopping
  session — recovery is client-rejoin within the session's lifetime.
- **FR-MED-09 (new)** — **Provider independence**: all media behavior is
  specified against the `MediaProvider` interface; the simulator implements
  it; vendor selection (D-2) changes configuration only (ADR-013; the
  comparison is in `MEDIA_PROVIDER_COMPARISON.md` — **not decided**).

### 3.19 Future integrations (hooks only)

- **FR-FUT-01…03** — as v0.1.0 (hardware provider interface frozen in
  Phase 3; social-commerce `external_origin`; payments channel registry).

## 4. Business rules (numbered, testable)

BR-01…BR-18 from v0.1.0 remain, with these **revisions** (review-driven):

- **BR-10 (revised, D-5)** — Stock is **reserved at checkout** (atomic
  conditional update), with a **configurable TTL**
  (`store_settings.reservation_ttl_minutes`, default 120); reservations are
  locked on postpaid acceptance, committed on prepaid confirmation /
  postpaid completion, released on cancellation, expired by sweep;
  idempotent operations; never held indefinitely.
- **BR-11 (revised)** — Order transitions conform to STATE_MACHINES.md §2;
  payment records conform to §3; payment rejection never destroys an order;
  every transition records actor + timestamp.
- **BR-12 (revised)** — Payment submission (customer) and confirmation
  (staff `payments:confirm`) are separate actions on separate machines;
  confirmation idempotent; at most one live attempt per order.
- **BR-14 (revised)** — Customer cancellation until a payment is
  `confirmed` (prepaid) or while `awaiting_acceptance`/pre-acceptance
  (postpaid); staff cancellation until `dispatched` (except `dispatched`
  itself — returns are off-platform); all with reason.
- **BR-15 (unchanged)** — Rate limits per API_SPECIFICATION.md §4 (values
  tunable via config; includes WS frame limits).
- **BR-19 (new, D-6)** — An unverified phone/email is never treated as
  proof of identity: it is a contact hint; `customer_phone_verified=false`
  until a future verification hook says otherwise; staff UIs display an
  "unverified" badge.
- **BR-20 (new, D-1)** — Order ID = `ANG-<store_code>-YYMM-XXXX`; store
  codes immutable once assigned; sequence gaps allowed on conflicts (safety
  over contiguity); uniqueness guaranteed by constraint under concurrency.

Remaining v0.1.0 BRs (01–09, 13, 16–18) unchanged in substance.

## 5. The live shopping workflow (happy path)

```
See Shelf → Request Assistance → Operator Navigates Camera →
Product Demonstration → Product Pinned → Customer Adds to Cart →
Order Created → Payment Submitted → Payment Confirmed →
Picker Fulfills → Order Completed
```

Customer enters `/shop/<slug>` (guest identity minted — store-scoped,
session-free); browses; joins a public session or requests 1:1 (session
ticket issued); operator recalls presets/moves camera (provider interface);
operator pins → `pin.created` + cart upsert; customer checks out → order +
**reservation** (`pending_payment` prepaid / `awaiting_acceptance` postpaid
default); customer pays the store externally and submits the reference →
payment `submitted` (order unchanged); staff confirm → payment `confirmed` +
order `confirmed` (stock committed); packing → picking → ready/dispatched →
completed (postpaid settles at handover). See STATE_MACHINES.md §6 for both
prepaid and postpaid step-by-step traces.

## 6. Order lifecycle (summary — authoritative version in STATE_MACHINES.md)

The v0.1.0 single mixed machine is **superseded**. Summary:

- **Order machine:** `draft`* → `pending_payment` (prepaid) or
  `awaiting_acceptance` (postpaid, default) or `confirmed` (postpaid,
  setting off) → `confirmed` → `packing` → `ready_for_pickup` |
  `dispatched` → `completed`; `cancelled` reachable per §2.2.
  (*`draft` exists only inside the checkout transaction.)
- **Payment machine (per attempt):** prepaid: `submitted → confirmed |
  rejected | void`; postpaid: `open_postpaid → settled | void`.
- Payment rejection leaves the order in `pending_payment`, alive and
  re-submittable.

## 7. Non-functional requirements

NFR-01…NFR-12 from v0.1.0 remain with these additions/revisions:

- **NFR-03 (revised)** — Degraded mode is stronger: if the media layer
  fails, **catalog browsing, cart, checkout and order tracking remain fully
  functional**; live sessions show a media status banner; rejoin within
  session lifetime after recovery.
- **NFR-06 (expanded)** — PDPA operational requirements are now a full
  checklist in `PRIVACY_COMPLIANCE.md` (controller/processor mapping, data
  inventory, retention, data-subject requests, breach response,
  third-party media processing, cross-border analysis). Items requiring
  professional legal verification are marked **LEGAL-VERIFY**; no
  compliance claim is made by referencing the law.
- **NFR-07 (expanded)** — Media resilience: adaptive bitrate with
  audio-only fallback; simulated degraded-network tests mandatory
  (TESTING.md §3.10); shopper route budget < 300 KB initial.
- **NFR-13 (new, D-3)** — **Hosting portability**: the architecture must
  remain deployable on any mainstream provider/region without redesign —
  no provider-proprietary services in the request path (object storage
  behind an interface, Postgres/Redis portable, SFU behind the media
  adapter); the comparison is in `HOSTING_RESIDENCY_COMPARISON.md` and the
  decision is **deferred**.

## 8. Contradictions, missing requirements, assumptions & risks

### 8.1 Review-identified contradictions — resolutions (all resolved)

| # | Item (v0.1.0 defect) | Resolution in v0.2.0 |
| --- | --- | --- |
| C-1 | Order/payment states mixed in one machine | Two machines (STATE_MACHINES.md); DB enums, API examples, tests aligned |
| C-2 | `PAYMENT_REJECTED` as order state destroyed valid orders | Payment-state only; order stays `pending_payment` (P6) |
| C-3 | Postpaid had no defined settlement moment | `open_postpaid → settled` exactly at handover (P4/O9/O10); acceptance gate before fulfillment |
| C-4 | WS auth via query-string tokens | First-message auth (API §7.1); no tokens in URLs |
| C-5 | Guest token "store-scoped" vs "session-scoped" contradictions | Store-scoped identity + session tickets (IDENTITY_DESIGN.md) |
| C-6 | Org-level staff had no attachment (org_manager) | `org_users` table + org-scoped `users:manage` endpoints (PERMISSIONS §3.6) |
| C-7 | Reservation model said "hold at creation" but never defined expiry/release | Full lifecycle with configurable TTL (STATE_MACHINES §4, FR-INV-01/02) |

### 8.2 Remaining assumptions (proceed unless objected)

A-02, A-03, A-05…A-16 from v0.1.0 stand. **A-14 is superseded** by the
approved-in-principle D-5 (its "reserve at creation" choice was confirmed;
expiry/release/commit now fully specified). New: **A-17** — reservation TTL
platform default 120 min (per-store configurable); **A-18** — session
ticket TTL 10 min; **A-19** — store codes are 2–8 uppercase letters
assigned by platform admins at store creation (collision-resistant,
checkable by humans).

### 8.3 Architectural risks (updated)

R-01…R-07 from v0.1.0 stand, updated: **R-01** now includes "media provider
lock-in" — mitigated by the provider-interface requirement (FR-MED-09) and
the D-2 comparison with migration/lock-in analysis; **R-08 (new)** —
reservation sweeps and order-code sequences are new contention points —
mitigated by `SKIP LOCKED` sweeps and per-store sequence tables with
retry loops, both covered by concurrency acceptance tests (T-RES).
**R-09 (new)** — guest abuse without OTP — mitigated by the D-6 protection
stack (rate limits, TTLs, revocation, restricted permissions) and audit
visibility.

## 9. Traceability

Every FR maps to tests and phases in `TRACEABILITY.md` (review §5
requirement — now a formal matrix document, generated and checked in CI
from Phase 1 onward).
