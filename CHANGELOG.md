# CHANGELOG

All notable changes to the ANGAZA platform are documented here.
Format follows [Keep a Changelog](https://keepachangelog.com/); versioning follows
[SemVer](https://semver.org/) once application code ships.

## [0.2.0] — 2026-12-17 — Technical-review revision (documentation only)

Responds to the *Independent Technical Review & Documentation Revision Order*.
No application implementation was started (authorization boundary respected);
the repository remains documentation + directory scaffold.

### Added

- `STATE_MACHINES.md` — authoritative, **separate** order & payment state
  machines; prepaid/postpaid workflows; rejection-keeps-order-alive;
  reservation interplay; concurrency rules.
- `IDENTITY_DESIGN.md` — store-scoped guest identities + per-session
  tickets (resolves the store-vs-session token contradiction); refresh
  rotation with reuse detection; D-6 abuse-protection stack.
- `PERMISSIONS.md` — consolidated permission matrix (audiences, 7 roles,
  per-endpoint scope/ownership/expected-errors; org-level staff management;
  frontend authorization boundaries).
- `TRACEABILITY.md` — formal Requirement → BR → Table → Endpoint →
  Permission → Test → Phase matrix (99 FRs) + review §5 check results.
- `PRIVACY_COMPLIANCE.md` — PDPA operational checklist with LEGAL-VERIFY
  markers (controller/processor split, inventory, retention, DSR, breach
  response, sub-processors, cross-border).
- `MEDIA_PROVIDER_COMPARISON.md` — D-2 decision input (5 candidates × 9
  axes; computed cost model; **decision left open**).
- `HOSTING_RESIDENCY_COMPARISON.md` — D-3 decision input (4 options × 8
  axes; portability confirmation; **decision left open**).
- `REVIEW_RESPONSE.md` — point-by-point change report (problem →
  resolution → documents affected).
- Database design: `stock_reservations`, `inventory_adjustments`,
  `store_settings` (configurable reservation TTL etc.), `refresh_tokens`,
  `guest_identities`, `guest_session_tickets`, `org_users`;
  **composite tenant FKs**; 37-row table-by-table ownership matrix.

### Changed

- Order/payment lifecycle redesigned (review §4.1): `PAYMENT_SUBMITTED` /
  `PAYMENT_REJECTED` are payment states, not order states; postpaid
  settlement defined exactly at handover; new `awaiting_acceptance` order
  state; customer-facing display-status mapping added.
- WebSocket authentication moved from query-string tokens to
  **first-message auth** with revocation frames (review §4.5).
- Stock model (D-5): reserve-at-checkout with atomic conditional updates,
  configurable expiry, lock/commit/release/expire lifecycle, idempotent
  operations, startup-recovery sweep.
- Order IDs per approved D-1: `ANG-<store_code>-YYMM-XXXX` with immutable
  store codes and per-store/day sequences.
- M1 scope-controlled to backend foundation only (review §6): catalog,
  cameras, sessions, frontend and hardware explicitly excluded.
- ADRs reorganized: accepted (001–005, 007, 009, 010, 011, 013–017 …),
  proposed (006 amended, 012), deferred (D-2/D-3/D-7/D-8/D-9 register);
  superseded v0.1.0 content kept for history.
- TESTING.md expanded: tenant probes through REST + WS + indirect
  composite-FK paths; state-machine matrices; T-RES-01 concurrency
  acceptance (exactly 10 of 20); media degraded-network suites; WS auth
  log-scan assertion; permission parity gate.

### Removed / Superseded

- v0.1.0's mixed order state machine, session-bound guest tokens,
  query-string WS auth, and unversioned "reserve at creation" stock rule —
  all superseded (see DECISIONS Part III).
- Duplicate package copies removed; single source of truth under `angaza/`.

## [0.1.0] — 2026-12-17 — Planning & Architecture package

Initial documentation package: SRS, architecture, ERD, API specification,
implementation roadmap (M1 + Phases 1–8), 10 ADRs, test strategy, README,
CHANGELOG; repository scaffold. Identified 6 open decisions and 16
assumptions. (Superseded items above were corrected by the 0.2.0 review.)
