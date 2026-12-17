# REVIEW_RESPONSE.md — Technical Review Response & Change Report

Version 0.2.0 · 2026-12-17 · Response to: *Independent Technical Review &
Documentation Revision Order* (this package's driving document)

For every correction required by the review: the original problem, the
resolution, and every document affected. Package version bumped 0.1.0 →
0.2.0. **No application implementation, migration, frontend component or
deployment artifact was created** — documentation revision only (review §9);
the repository scaffold still contains directories + `.gitkeep` only.

## A. Project Owner decisions (review §3) — reflection audit

| Decision | Status per review | How reflected | Docs touched |
| --- | --- | --- | --- |
| D-1 Order ID `ANG-STORE-YYMM-XXXX` | Approved | `stores.store_code` (immutable, unique); sequence per store/EAT day; `UNIQUE(store_id, order_date, seq)` + retry; UUID PK retained; code exposes nothing beyond public store code; concurrency-safe generation specified | REQUIREMENTS (BR-20, FR-ORD-01, FR-STO-04, A-19), DATABASE_SCHEMA §4.1/§4.9/§7, ADR-005, API §1/§3.2 example, TRACEABILITY (T-ORD-02), TESTING §3.3 |
| D-2 Media provider | Open — comparison required | Five candidates across all nine required axes; cost model computed in code (`scripts/angaza_cost_models.py`); simulator independent of choice; provider stays behind `MediaProvider` interface; **no selection made** | MEDIA_PROVIDER_COMPARISON.md (new), ADR-006 (amended), ADR-013, ARCHITECTURE §2/§7, REQUIREMENTS (FR-MED-09, R-01), IMPLEMENTATION_PLAN (D-2 trigger), DECISIONS Part IV |
| D-3 Hosting/residency | Open — comparison required | Four options across all eight required axes; portability confirmed by construction (NFR-13 rules); PDPA items marked LEGAL-VERIFY; **no selection made** | HOSTING_RESIDENCY_COMPARISON.md (new), ARCHITECTURE §9, ADR-017, REQUIREMENTS (NFR-13), PRIVACY_COMPLIANCE §3.9, DECISIONS Part IV |
| D-4 React + TS + Vite | Approved | Five-app ecosystem documented: shared UI (permission-prop), generated API client, authentication boundaries & frontend authorization | ADR-007, ARCHITECTURE §3/§10, PERMISSIONS §4, README |
| D-5 Reservation at checkout + configurable expiry | Approved in principle | Full lifecycle (atomic reserve, expire, release, commit, postpaid lock, cancellation, rejection interplay, recovery); TTL is a store setting, never hardcoded; concurrency acceptance test defined | STATE_MACHINES §4–5, DATABASE_SCHEMA (§4.4 `stock_reservations`, `store_settings`, `inventory_adjustments`), REQUIREMENTS (FR-INV-01..04, BR-10), ADR-014, TESTING §3.9, API §3.5 settings endpoint, TRACEABILITY |
| D-6 No mandatory OTP | Approved | Guests browse/join/assist/cart with no OTP; abuse stack (rate limits, TTLs, revocation, restricted permissions, ownership checks); unverified phone flagged and never treated as identity; future verification hooks reserved | IDENTITY_DESIGN §5, ADR-015, REQUIREMENTS (BR-19, FR-IDN-03..07), DATABASE_SCHEMA (`customer_phone_verified`), PERMISSIONS (guest set), TESTING §3.1, PRIVACY §2 |

## B. Mandatory corrections (review §4) — item by item

| # | Original problem (v0.1.0) | Resolution (v0.2.0) | Docs affected |
| --- | --- | --- | --- |
| 4.1 | Order & payment states mixed in one machine; `PAYMENT_REJECTED` as order state could destroy valid orders; postpaid settlement moment was not defined anywhere | Two independent machines with transition tables, actors, preconditions, side effects, audit events; payment rejection keeps order `pending_payment`; prepaid submit≠confirm; postpaid fulfillment gated on acceptance and settles exactly at handover | STATE_MACHINES.md (new, authoritative), DATABASE_SCHEMA enums, API (§1, §2 error codes, §3.6 endpoints, §6 examples), REQUIREMENTS §6/BR-11/12/14, TESTING §3.3–3.4, TRACEABILITY |
| 4.2 | Guest tokens described as both store- and session-scoped; identity bound to session join | Store-scoped `guest_identities` + short-lived per-session tickets; cart/checkout/tracking never require a session; token expiry/revocation/upgrade documented | IDENTITY_DESIGN.md (new), DATABASE_SCHEMA §4.2, ADR-008, API §3.1/§7.1, REQUIREMENTS FR-IDN-03/04, FR-CRT-01, TESTING §3.1/§3.2 |
| 4.3 | No token persistence tables; tenant consistency relied on convention; no ownership matrix; missing refresh-token table | `refresh_tokens` (rotation/reuse chains), `guest_identities`, `guest_session_tickets` added; **composite FKs** make cross-store order→product/payment→channel/picking→order impossible; **table-by-table ownership matrix** (39 tables: org/store ownership, FKs, uniques, scope, retention); UUIDs explicitly not isolation | DATABASE_SCHEMA §1/§4/§5, ARCHITECTURE §5, ADR-002/011, TESTING §3.2 (REST+WS+indirect probes), TRACEABILITY §13 |
| 4.4 | Permissions ad hoc; org-level staff management missing; audiences implicit; picker-vs-fulfillment ambiguity | Consolidated PERMISSIONS.md: 7 roles, per-endpoint audience/permission/org-scope/store-scope/ownership/expected-401-403-404; org-manager multi-store access; `orders:fulfill` narrowed to O6–O10; `payments:confirm` store_admin only (ADR-012); CI parity gate | PERMISSIONS.md (new), ADR-012, API (permission references), TESTING §3.7, TRACEABILITY, REQUIREMENTS FR-RBAC-05 |
| 4.5 | WS bearer tokens in query strings (log leakage); cookie/CSRF/rotation details unspecified | First-message WS auth (no tokens in URLs); refresh rotation + reuse detection; cookie policy (HttpOnly/Secure/SameSite=Strict, path-scoped) + custom-header CSRF defense; revocation on logout/suspension; rate limits + replay protection | IDENTITY_DESIGN §4/§6, ADR-011/016, API §7.1, TESTING §3.1/§3.5 (log-scan assertion), ARCHITECTURE §8 |
| 4.6 | Reservation model said "reserve at creation" but never defined expiry/release/commit; risk of indefinite holds | Full lifecycle in STATE_MACHINES §4: reserve (atomic) → lock (postpaid) → commit (prepaid confirm / postpaid complete) → release (cancel) → expire (configurable TTL sweep, startup recovery); `stock_reservations` + `store_settings.reservation_ttl_minutes` + `inventory_adjustments` ledger; T-RES-01 exactly-10-of-20 concurrency acceptance | STATE_MACHINES §4–5, DATABASE_SCHEMA §4.4, ADR-014, REQUIREMENTS FR-INV-01..04/BR-10, TESTING §3.9, API, TRACEABILITY |
| 4.7 | Media design lacked resilience detail and was coupled to a vendor | Low-bandwidth media architecture: adaptive bitrate (simulated layer switching), audio-only fallback, catalog continuity when video down, audio permissions, outage recovery/rejoin, per-store usage metering — all specified against the `MediaProvider` interface; vendor comparison delivered, decision open | ARCHITECTURE §7, REQUIREMENTS FR-MED-04..09/NFR-03/NFR-07, MEDIA_PROVIDER_COMPARISON.md, ADR-013, TESTING §3.6, IMPLEMENTATION_PLAN P3/P4 ACs |
| 4.8 | Privacy was a law reference, not an operational plan | PRIVACY_COMPLIANCE.md: controller/processor split, personal-data inventory, purpose/minimization, retention & deletion, DSR runbook, anonymization, breach response, third-party media processing, hosting/cross-border; every legally-dependent item marked **LEGAL-VERIFY**; no compliance claim made | PRIVACY_COMPLIANCE.md (new), REQUIREMENTS NFR-06/§8.3, HOSTING/MEDIA comparisons (LEGAL-VERIFY cross-refs), IMPLEMENTATION_PLAN P8 |
| 4.9 | Package gaps | All nine required documents delivered at v0.2.0 (README, REQUIREMENTS, ARCHITECTURE, DATABASE_SCHEMA, API_SPECIFICATION, IMPLEMENTATION_PLAN, DECISIONS, TESTING, CHANGELOG) plus six new companions (STATE_MACHINES, IDENTITY_DESIGN, PERMISSIONS, TRACEABILITY, PRIVACY_COMPLIANCE, REVIEW_RESPONSE) and the two comparisons; duplicate copies removed (single source under `angaza/`, mirrored once to `download/`); link/section check run (§D below) | README (index), CHANGELOG 0.2.0, all |

## C. Consistency verification (review §5) — executed and passing

| Check | Method | Result |
| --- | --- | --- |
| Every FR → BR → table → endpoint → permission → test → phase | TRACEABILITY.md formal matrix (99 FR rows) | ✔ complete |
| All DB entities in schema & ERD | Automated: ERD entities ↔ §4 tables ↔ §5 matrix | ✔ 39/39 |
| Every endpoint has a permission | PERMISSIONS.md §3 covers all API_SPECIFICATION routes | ✔ (+ CI parity gate) |
| Every state exists in schema | Enum tables vs STATE_MACHINES transition lists | ✔ (order 9, payment 6, reservation 4) |
| Every event has an authorized recipient | API §7.3 recipient column | ✔ 20/20 event types |
| Module boundary respect | ARCHITECTURE §4 invariants + import-linter gate | ✔ documented |
| Six owner decisions correctly represented | §A audit above | ✔ D-2/D-3 remain open |
| M1 = approved foundation only | IMPLEMENTATION_PLAN M1 list vs review §6 | ✔ exclusions explicit |
| Internal links & section references | Automated scan of `](x.md` links + section anchors | ✔ (see verification log) |
| No placeholders or leftover marker text | Automated scan | ✔ |

## D. Remaining ambiguities — reported, not silently resolved

1. **D-2 and D-3 are open by instruction** — comparisons delivered, decisions
   await the Project Owner (DECISIONS Part IV triggers).
2. **Reservation TTL default (120 min)** — configurable per store; the
   *platform default value* is a business default the Owner may tune (A-17).
3. **Postpaid acceptance default = true** (staff accepts before packing) —
   a deliberate safety bias; Owner may flip the default (A: store_settings).
4. **[A-nn] assumptions** (REQUIREMENTS §8.2) remain open for objection in
   this review round; none were silently re-decided except where the review
   itself resolved them (A-14 → D-5).
5. **LEGAL-VERIFY items** (PRIVACY_COMPLIANCE) require Tanzanian counsel —
   engineering cannot close them.

## E. Authorization-boundary statement (review §9)

- Documentation revision only: **no** application code, no Alembic
  migration files, no frontend components, no deployment infrastructure
  were written. The `backend/`, `frontend/`, `deploy/` trees remain
  scaffold-only (`.gitkeep`).
- D-2 (media provider) and D-3 (hosting/residency) were **not** converted
  into accepted ADRs: they remain open with delivered decision inputs.
- Approved-for-documentation items (D-1 format, React+TS+Vite, reservation
  with configurable expiry, no mandatory OTP) are reflected as binding
  requirements; M1 remains backend-foundation-only and awaits explicit
  approval of this package before any implementation begins.