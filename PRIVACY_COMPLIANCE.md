# PRIVACY_COMPLIANCE.md — ANGAZA PDPA Implementation & Operations Checklist

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §4.8**

Scope: expand the privacy requirement (NFR-06) into an implementation and
operations checklist under Tanzania's **Personal Data Protection Act, 2022
(PDPA)**, administered by the Personal Data Protection Commission (PDPC).
**This document does not claim legal compliance.** Referencing the law is
not compliance (review §4.8). Every item whose correct answer depends on
legal interpretation is marked **LEGAL-VERIFY** and requires Tanzanian
counsel / PDPC guidance before launch. Angaza's compliance position also
depends on two open decisions (D-2 media provider, D-3 hosting/residency),
which is precisely why those decisions are not made in this revision.

## 1. Angaza's role split: controller vs processor (LEGAL-VERIFY)

| Data flow | Angaza's role | Notes |
| --- | --- | --- |
| Platform accounts (org/staff users), billing, subscription records | Angaza = **controller** | Angaza decides purposes (operating the SaaS) |
| Customer personal data inside a store's tenant (names, phones, orders, carts, session participation) | Angaza = **processor** for the merchant org; the **merchant org is the controller** | Store decides purposes (selling); Angaza processes on its behalf |
| Guest identities, pseudonymous shopping data | Processor for the merchant | Pseudonymous ≠ anonymous: still personal data while linkable |
| Live video/audio of customers and staff (1:1 sessions) | Processor for the merchant | Faces/voices are personal data; media provider is a **sub-processor** — DPA chain required (D-2 open) |
| Audit logs containing user identifiers | Controller (security purpose) | Retention 3y (NFR-06) |

The controller/processor split drives the merchant-facing terms (org
onboarding must include a data-processing agreement) and the platform
privacy notice. **LEGAL-VERIFY:** the exact registration obligations for
Angaza (as controller) and what the PDPC expects merchants to register —
the PDPA requires data-controller registration (pdpc.go.tz), and the
practical onboarding checklist for tenants must be confirmed with counsel.

## 2. Personal data inventory (what we actually hold)

| Category | Fields | Storage | Retention (NFR-06) |
| --- | --- | --- | --- |
| Staff/platform user accounts | email, phone, name, argon2id hash, roles, last-IP in audit | `users`, `org_users`, `store_users`, `audit_logs` | account life; anonymize on deletion (BR-16) |
| Auth tokens | refresh-token hashes, guest identity rows, session tickets | `refresh_tokens`, `guest_identities`, `guest_session_tickets` | purge at expiry +30d / +90d |
| Customer order data | name, phone (**unverified** by default, D-6), delivery address, order contents, payment references | `orders`, `order_items`, `payments` | 7y (tax; merchant-controlled export) |
| Live session participation | session joins, queue events, pins | `session_participants`, `session_queue`, `session_pins` | metadata 1y |
| Live media | video/audio streams (transient via SFU), no MVP recording | media layer only (not persisted by Angaza) | not retained (LEGAL-VERIFY provider defaults) |
| Notifications | recipient refs, payload snapshots | `notifications` | purge 180d |
| Technical logs | request ids, IPs, user-agent (token tables), **no PII in app logs** (NFR-11) | `audit_logs`, log files | 3y audit / short-lived app logs |

Purpose limitation & minimization are built in: guests can transact with a
pseudonymous handle; phones are optional hints until verification exists
(D-6); no OTP flows (no SMS traffic to protect); no tracking across stores
(store-scoped identities, IDENTITY_DESIGN §2); no third-party analytics
cookies in the MVP design.

## 3. Checklist by review §4.8 area

### 3.1 Data controller & processor responsibilities
- [ ] Angaza registers with the PDPC as required for its controller activities (**LEGAL-VERIFY** scope/timing).
- [ ] Merchant onboarding includes a DPA (processor commitments, sub-processor list, breach-notification cooperation).
- [ ] Sub-processor register maintained (media provider per D-2, hosting per D-3, any SMS/email provider in Phase 8) with change notices to merchants.
- [ ] RACI: who at Angaza answers data-subject requests (below) vs who at the merchant.

### 3.2 Personal data inventory
- [ ] §2 table kept current in CI-visible docs; new columns/migrations reviewed against it (migration checklist item).
- [ ] Data-flow map maintained (shopper PWA → API → DB; media path ← SFU; no other copies).

### 3.3 Purpose limitation & minimization
- [x] By design: pseudonymous guests; optional unverified contact; store-scoped identities (no cross-store profiling); minimal order contact fields.
- [ ] Review gate: any new field/endpoint that adds personal data requires a checklist entry (docs review, Phase 8 audit).

### 3.4 Retention & deletion
- [ ] Implement retention sweeps per §2 (token purges, notification purge, session metadata 1y, guest purge 90d post-expiry).
- [ ] Order data 7y for tax is a *merchant* obligation; Angaza provides export + per-tenant deletion workflows (offboarding).
- [ ] Backup retention aligned (backups age out within NFR-10 windows); deletion requests honored on next backup cycle (**LEGAL-VERIFY** backup-erasure expectations).

### 3.5 Data subject requests (DSR)
- [ ] Merchant-facing DSR runbook: access, correction, deletion, objection (merchant = controller of customer data; Angaza assists).
- [ ] Staff-user DSRs (Angaza = controller): access/export and deletion with audit retention (BR-16 anonymization keeps aggregates intact).
- [ ] SLA for DSR handling documented (reasonable period per PDPA — **LEGAL-VERIFY** exact timelines).

### 3.6 User anonymization
- [x] Design: soft-delete + PII scrub while keeping FK integrity and aggregates (BR-16: anonymized PII, retained aggregates).
- [ ] Verify in tests that deleted users' names/emails/phones are gone from live tables (retention in audit hashes/references only).

### 3.7 Security incident & breach response
- [ ] Incident-response plan with PDPA breach notification duty: the PDPA requires notifying the PDPC of security breaches affecting personal data (pdpc.go.tz guidance) — procedure: detect (audit/monitoring) → assess → notify PDPC (**LEGAL-VERIFY**: timeline & form per current PDPC rules) → notify affected merchants (processor duty) → remediate + post-mortem.
- [ ] 24/7 paging contact documented in ops runbook (Phase 8 deliverable).

### 3.8 Third-party media processing
- [ ] DPA + cross-border transfer assessment with the chosen media provider (D-2 open) before any customer stream transits it (**LEGAL-VERIFY**).
- [ ] No-recording default in MVP; if recording is ever enabled, retention + DSR handling must exist first.
- [ ] SFU token scoping (session-bound, short TTL — FR-MED-08) documented as the access-control measure.

### 3.9 Hosting & cross-border data
- [ ] D-3 decision must consume §HOSTING_RESIDENCY_COMPARISON.md + this checklist (both LEGAL-VERIFY tagged).
- [ ] Cross-border transfer analysis: the PDPA restricts transfers to jurisdictions without adequate protection (Part V) (**LEGAL-VERIFY** what this requires for SA / EU / US processing of Tanzankan data).
- [ ] Data-residency note in merchant agreements reflecting the chosen option.

## 4. Merchant-facing obligations (we enable, merchant executes)

- Merchant is the controller of shopper data: they must register with the PDPC
  as data controllers if required (**LEGAL-VERIFY**), handle shopper DSRs,
  and lawfully use the contact data Angaza shows them (phone for delivery).
- Angaza provides per-store data export (orders/customers CSV), user
  deletion workflows, and the audit trail supporting their accountability.

## 5. Timeline & ownership (who does what, when)

| Item | Phase | Owner |
| --- | --- | --- |
| DPA templates + sub-processor register | Phase 7 (SaaS admin) prep, legal draft | Legal (external) + Platform |
| Retention sweeps implementation | Phase 2–6 as the tables land | Backend |
| DSR runbook + anonymization tests | Phase 6 | Backend + Support |
| Breach-response plan + drill | Phase 8 | Platform + Ops |
| Media provider DPA | Before first real-camera pilot (post D-2) | Legal + Platform |
| PDPC registration & final legal sign-off | Before public launch | Legal (external) — **LEGAL-VERIFY** all §3 items |

## 6. Sources

- PDPA 2022 (act text via AfricanLII):
  https://africanlii.org/fr/akn/tz/act/gn/2023/395b-1/eng@2023-06-13
- PDPC (commission, registration, guidance): https://pdpc.go.tz
- DLA Piper Tanzania guide (law structure, Parts V/VI — cross-border,
  data-subject rights): https://www.dlapiperdataprotection.com/countries/tanzania/law.html
- Compliance-oriented summary incl. breach notification duty:
  https://hlola.io/guides/tanzania-pdpa-compliance
- Cross-border transfer restrictions analysis:
  https://legalblogs.wolterskluwer.com/arbitration-blog/the-tanzanian-personal-data-protection-act-pdpa-and-its-applicability-in-arbitration-proceedings
