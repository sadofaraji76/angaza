# DECISIONS.md — Architecture Decision Records (ADRs)

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §2, §3, §7(10)**

Status vocabulary: **Accepted** (binding — approved by the Project Owner or
confirmed by review §2 as preserved architecture) · **Proposed** (default
chosen, awaiting approval) · **Deferred** (decided to decide later, with a
trigger) · **Superseded** (replaced; kept for history).

## Part I — Project Owner decisions (review §3, binding)

| # | Decision | Status | Reflection |
| --- | --- | --- | --- |
| **D-1** Human Order ID `ANG-STORE-YYMM-XXXX` | **Approved** | ADR-005 rev: store_code column, per-store/day sequence, UUID PK, no tenant/customer info in code, concurrency-safe (BR-20) |
| **D-2** Media provider | **Open** | ADR-013 keeps providers behind the `MediaProvider` interface; comparison delivered (`MEDIA_PROVIDER_COMPARISON.md`); **no selection made** |
| **D-3** Hosting / data residency | **Open** | NFR-13 portability rules; comparison delivered (`HOSTING_RESIDENCY_COMPARISON.md`); **no selection made** |
| **D-4** Frontend: React + TypeScript + Vite | **Approved** | ADR-007 rev: five-app monorepo, generated client, shared UI, auth boundaries (PERMISSIONS §4) |
| **D-5** Stock reservation at checkout + configurable expiry | **Approved in principle** | ADR-014: full lifecycle (reserve/lock/commit/release/expire), `store_settings.reservation_ttl_minutes`, idempotent ops, recovery sweep |
| **D-6** No mandatory OTP in MVP | **Approved** | ADR-015: guest abuse-protection stack; unverified contact flagged (BR-19); verification hooks reserved |

## Part II — ADRs

### ADR-001 — Modular monolith for MVP — **Accepted** (review §2.1)
Unchanged from v0.1.0. Single FastAPI deployable, 16 bounded-context
modules, CI import-linter, extraction seams documented.

### ADR-002 — Tenant isolation: scoping columns + repository enforcement + composite FKs — **Accepted, strengthened**
v0.1.0 defined TenantContext + TenantRepository scoping and 404-not-403.
The review (§4.3) required not relying on UUIDs alone. **v0.2.0 adds the
database layer: composite foreign keys (`(id, store_id)` parents) make
cross-store references physically impossible** for order→product,
payment→channel, picking→order, cart→product, reservation→product
(DATABASE_SCHEMA §1). RLS remains Phase-8 defense-in-depth. UUIDs are
anti-enumeration only.

### ADR-003 — Camera abstraction, simulator first — **Accepted** (review §2.6)
Unchanged. `CameraProvider` interface; `SimulatedCameraProvider` implements
the full contract including degraded-network emulation (FR-MED-04);
hardware stub refuses-unconfigured; identical contract suites for both.

### ADR-004 — Store-owned payment channels; no escrow, no gateway — **Accepted** (review §2.7, §2.8)
Unchanged in substance. v0.2.0 adds the review-driven split: payment
records form their own state machine (STATE_MACHINES §3) with
submit/confirm as separate customer/staff actions, postpaid
settlement-at-handover, and rejection that never destroys an order.

### ADR-005 — Human-readable Order IDs — **Accepted (D-1 approved format)**
`ANG-<store_code>-YYMM-XXXX`, e.g. `ANG-WAT-2612-0147`. `stores.store_code`
(2–8 uppercase letters, A-19) is stable and immutable; sequence per store
per EAT day with `UNIQUE(store_id, order_date, seq)` + retry-on-conflict;
gaps allowed (safety over contiguity); UUID stays the internal/external API
key; the displayed code exposes nothing beyond the public store code.
Capacity note: 4 digits hold 9,999 orders/store/day — a store exceeding
that widens to 5 digits via a documented migration (not silently).

### ADR-006 — Live video via WebRTC SFU; **vendor selection deferred (D-2 open)** — **Proposed → amended**
v0.1.0 proposed third-party managed SFU. The review ordered: no final
selection; prepare comparison; keep provider replaceable. **v0.2.0:**
transport remains WebRTC-through-an-SFU (HLS latency is unusable for
"show me the bottom shelf"; mesh exposes camera credentials); everything
Angaza builds speaks the `MediaProvider` interface; the simulator
implements it; candidates compared across cost/latency/bandwidth/
reliability/security/recording/regions/ops/lock-in
(MEDIA_PROVIDER_COMPARISON.md). Decision trigger: after Phase 4 pilot
metrics, before any real-camera pilot (IMPLEMENTATION_PLAN dependency
notes).

### ADR-007 — React + TypeScript + Vite monorepo, five apps — **Accepted (D-4 approved)**
pnpm monorepo: `shopper-pwa`, `operator-dashboard`, `picker-dashboard`,
`store-admin`, `platform-admin` (React 19 + Vite SPAs; shopper is a PWA);
`packages/api-client` generated from OpenAPI; `packages/ui` shared
components (permission-prop driven); `packages/shared` (i18n sw/en, Money,
permission map). Frontend authorization: route guards from the same
permission map; server always enforces (PERMISSIONS §4). No SSR
(dashboards behind auth; PWA optimized for low bandwidth).

### ADR-008 — AuthN: JWT + rotating refresh + guest identity/tickets — **Accepted, redesigned** (review §4.2)
v0.1.0's "guest token bound to one store **and one session**" was
contradictory. v0.2.0 (IDENTITY_DESIGN.md): staff JWT 15 min +
rotating-refresh chain (reuse detection revokes chain); **store-scoped
guest identities** (long-lived, rolling TTL) for browse/cart/checkout/
tracking; **session tickets** (short-TTL, one live per session) for
in-session actions (media, session WS, being pinned). No OTP (D-6).
Optional one-way account upgrade; unverified contacts flagged (BR-19).

### ADR-009 — Real-time: WS + Redis pub/sub, seq + replay — **Accepted, amended**
Unchanged core (monotonic seq, bounded replay, `state.resync`). Amendments:
WS auth is **first-message** (never query strings — review §4.5);
revocation frames + cross-replica connection registry; new events
(`media.status`, `payment.*`, `order.display_status_changed`,
`auth.revoked`) each with authorized-recipient checks at delivery.

### ADR-010 — Money & time: integer minor units, explicit currency, UTC/EAT — **Accepted**
Unchanged.

### ADR-011 — Refresh-token persistence, rotation & reuse detection — **Accepted (new)**
`refresh_tokens` table: hashed opaque tokens (HttpOnly/Secure/SameSite=
Strict cookie, path-scoped), rotation chain with `replaced_by_id`, reuse
detection walking the chain and revoking it, audit event
`auth.refresh_reuse_detected`, revocation on logout/suspension. Fixes the
review §4.3 gap ("missing refresh-token persistence and rotation/revocation
tables").

### ADR-012 — Payment confirmation authority: store_admin only — **Proposed (new)**
`payments:confirm` defaults to store_admin; operators/pickers never hold
it; org managers do not confirm store payments (separation of duties in
the MVP model). Custom role configuration deferred to Phase 7. This is the
resolution record for the review §4.4 picker/fulfill ambiguity.

### ADR-013 — Media provider interface & vendor independence — **Accepted (new; D-2 open)**
`MediaProvider` is the only component knowing the vendor; simulator
implements it for all MVP work; `media_sessions.provider` is an abstract
label; usage metering (FR-MED-06) is provider-agnostic; A/B adapter trials
are feasible so D-2 can be decided on measured data. Adaptive bitrate,
audio-only fallback and catalog continuity are interface-level
requirements (FR-MED-04/05/09) independent of vendor.

### ADR-014 — Stock reservation lifecycle — **Accepted (D-5 approved in principle)**
Reserve at checkout (atomic conditional UPDATE — no read/write window);
configurable TTL (`store_settings.reservation_ttl_minutes`, default 120,
never hardcoded); lock on postpaid acceptance (removes expiry); commit on
prepaid confirmation and postpaid completion; release on cancellation;
expire via ≥60 s sweep + startup recovery; idempotent operations; ledger
for every on_hand mutation. Concurrency acceptance: T-RES-01 exactly-10-of-20.

### ADR-015 — Guest access without OTP; abuse protections — **Accepted (D-6 approved)**
No OTP for browsing, public sessions, 1:1 requests, carts. Protections:
rate limits (BR-15), guest TTL + revocation sweeps, store-scoped identity,
ownership-checked order access, minimal permission set, audit visibility.
Unverified phone/email are contact hints only (`customer_phone_verified`
flag, staff badges). `identity.verify_contact()` reserved as a no-op seam.

### ADR-016 — WebSocket authentication: first message — **Accepted (new)**
No tokens in URLs (proxy log leakage). Unauthenticated connect →
`auth_required` → client `auth` frame (identity token + session ticket
where applicable) → `auth.ok` or policy close codes (4401/4403/4408/4415).
Same path for browser and non-browser clients; subscriptions derived from
claims; revocation supported mid-connection.

### ADR-017 — Hosting portability (NFR-13) — **Accepted (new; D-3 open)**
Request path limited to Postgres, Redis, S3-compatible storage, static
serving, media adapter. No proprietary services. Any of H1–H4
(HOSTING_RESIDENCY_COMPARISON.md) is deployable without code change;
re-hosting is an ops activity. Decision deferred to the Project Owner
after PDPA legal review + D-2 shortlist.

## Part III — Superseded v0.1.0 content (kept for history)

| v0.1.0 item | Fate |
| --- | --- |
| Single mixed order/payment state machine (incl. `PAYMENT_SUBMITTED`/`PAYMENT_REJECTED` as order states) | **Superseded** by STATE_MACHINES.md (two machines; ADR-004 rev, review §4.1) |
| "Reserve at creation, convert at confirmed" (A-14) without expiry/release spec | **Superseded** by ADR-014 full lifecycle (D-5) |
| Guest token "bound to one active session" | **Superseded** by ADR-008 identity/ticket split (review §4.2) |
| WS auth via `?token=` query parameter | **Superseded** by ADR-016 first-message auth (review §4.5) |
| Open-decision D-1/D-4/D-5/D-6 rows | **Resolved** (approved by review §3); D-2/D-3 remain open with triggers |

## Part IV — Open-decisions register (post-revision)

| # | Decision | Owner | Input document | Trigger / due point |
| --- | --- | --- | --- | --- |
| D-2 | Media provider (M1–M5 or hybrid) | Project Owner | MEDIA_PROVIDER_COMPARISON.md | after Phase 4 pilot metrics; before any real-camera pilot (Phase 8) |
| D-3 | Hosting provider & region/residency (H1–H4) | Project Owner | HOSTING_RESIDENCY_COMPARISON.md | after PDPA legal review + D-2 shortlist; before Phase 8 deployment config |
| D-7 | SMS/email provider for outbound notifications (D-6 hook) | Project Owner | REQUIREMENTS A-11 | Phase 8 |
| D-8 | Custom role configuration UI (ADR-012 deferral) | Project Owner | PERMISSIONS §2 note | Phase 7 review |
| D-9 | Recording feature (if ever) | Project Owner | MEDIA comparison §3 row; PRIVACY §3.8 | explicit product decision; PDPA analysis first |

Per review §9, **D-2 and D-3 must not be converted into accepted ADRs by the
engineering team**; they stay Proposed/Deferred until the Project Owner
decides.
