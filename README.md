# ANGAZA

**See the Shelf. Order Live.**

Angaza is a production-oriented, multi-tenant B2B2C Live-Commerce SaaS platform. Customers enter a participating store's digital experience, watch its shelves over live video, request operator assistance, see products demonstrated, have products pinned into a structured cart, check out with a unique Order ID, pay through the **store's existing payment channels** (Lipa Namba, bank transfer, pay on delivery, pay on pickup), and track fulfillment. Store operators run the live sessions; pickers fulfill confirmed orders.

- **Initial market:** Tanzania (TZS, Swahili + English, EAT / UTC+3).
- **Model:** modular monolith, API-first, multi-tenant with strict server-side tenant isolation (repository scoping + composite foreign keys).
- **Hardware-independent:** a camera abstraction layer (`SimulatedCameraProvider` / `HardwareCameraProvider`) makes the entire workflow testable without physical cameras — and independent of the live-video vendor.

## Status

**Phase 0 — Planning & Architecture, revision 0.2.0** is complete. The full workflow is designed end-to-end.

**Implemented on `main`:**
- **Backend foundation** — M1/M2 migrations `0001`–`0003` (PostgreSQL 17 via Alembic), modular monolith structure under `backend/`.
- **Frontend monorepo** — React 19 + TypeScript + Vite (pnpm workspace) under `frontend/`:
  - `apps/shopper-pwa` — live landing page (EN/SW, mobile nav, approved Swahili tagline *"Tazama Bidhaa. Nunua Live."*)
  - `apps/operator-dashboard`, `apps/picker-dashboard`, `apps/store-admin`, `apps/platform-admin` — scaffolded
  - `packages/ui`, `packages/shared`, `packages/api-client`

**In progress — not yet on `main`:**
- **Merchant Onboarding V2** (`feat/merchant-onboarding-v2`) — designed and reported in Batch 1 and Batch 2, but commits `2ac6443` and `9e46d36` are not present in this repository. See Known Limitations.

**Decision state:** D-1 (Order ID format), D-4 (React + TypeScript + Vite), D-5 (stock reservation with configurable expiry) and D-6 (no mandatory OTP in MVP) are **approved and reflected**. D-2 (media provider) and D-3 (hosting / data residency) are **open decisions** — decision-input comparisons are delivered (`MEDIA_PROVIDER_COMPARISON.md`, `HOSTING_RESIDENCY_COMPARISON.md`), selections deferred to the Project Owner.

## Quickstart

### Frontend (landing page)

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm --filter shopper-pwa dev --host 0.0.0.0
```

Open `http://localhost:5173/angaza/`. Run all frontend tests:

```bash
pnpm -r test
```

### Backend

Requires a running PostgreSQL. Migrations are reversible:

```bash
cd backend
# export DATABASE_URL="postgresql+psycopg://angaza@127.0.0.1:5432/angaza"
alembic upgrade head
alembic downgrade -1
alembic upgrade head
```

## Technology foundation

- **Backend:** Python 3.12, FastAPI, PostgreSQL 16, SQLAlchemy 2.0 (async), Alembic, Pydantic v2, REST + WebSockets (first-message auth).
- **Frontend (approved D-4):** React 19 + TypeScript + Vite — pnpm monorepo with five apps (Shopper PWA, Operator, Picker, Store Admin, Platform Admin) sharing an OpenAPI-generated `api-client`, `ui` and `shared` packages.
- **Infra:** Docker images portable across providers (NFR-13); Redis for pub/sub, event replay and rate limiting; media layer behind the `MediaProvider` interface (vendor undecided — D-2).

## Repository layout

`ARCHITECTURE.md` §10 — backend modules (16), frontend apps (5) + packages (3), deploy, scripts, docs.

## Known Limitations

- **Merchant Onboarding V2** — the `feat/merchant-onboarding-v2` branch points at `main` (`80e8cf9`) in this repository. The Batch 1 and Batch 2 reports describe commits `2ac6443` and `9e46d36` that exist only on the machine where the work was built; they have not been pushed here. `0004_onboarding_v2.py` is not present in `backend/alembic/versions/` on this clone.
- **Decision D-2 (media provider)** and **D-3 (hosting / data residency)** remain open.
- **AI verification provider**, **malware scanner**, and **welcome email sender** are interface seams only (per Batch 1 report).

## Releases

No releases published yet.
## Documentation index

| Document | Contents |
| --- | --- |
| [`REQUIREMENTS.md`](REQUIREMENTS.md) | System Requirements Specification: scope, personas, 99 functional requirements, business rules, NFRs, resolved contradictions, risks |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | Software Architecture Document: context, containers, module map, tenancy enforcement, low-bandwidth media design, security architecture, hosting-portable deployment view |
| [`STATE_MACHINES.md`](STATE_MACHINES.md) | **Authoritative** order & payment lifecycle: two independent state machines, prepaid/postpaid workflows, reservation interplay, concurrency rules |
| [`DATABASE_SCHEMA.md`](DATABASE_SCHEMA.md) | Entity-relationship design: ERD, 39 tables with constraints/indexes, composite tenant FKs, table-by-table ownership matrix |
| [`API_SPECIFICATION.md`](API_SPECIFICATION.md) | Versioned REST API (`/api/v1`), error model, rate limits, first-message WebSocket authentication, 20-event real-time protocol |
| [`IDENTITY_DESIGN.md`](IDENTITY_DESIGN.md) | Customer identity & guest access: store-scoped identities, session tickets, token inventory, refresh rotation & reuse detection, D-6 abuse protections |
| [`PERMISSIONS.md`](PERMISSIONS.md) | Consolidated permission matrix: audiences, roles, per-endpoint permissions/scopes/ownership checks, frontend authorization boundaries |
| [`IMPLEMENTATION_PLAN.md`](IMPLEMENTATION_PLAN.md) | Phases M1, 1–8 with acceptance criteria; M1 scope-controlled to backend foundation |
| [`DECISIONS.md`](DECISIONS.md) | ADRs (accepted / proposed / deferred / superseded), Project Owner decision audit, open-decisions register |
| [`TESTING.md`](TESTING.md) | Test strategy: pyramid, critical suites (tenant isolation REST+WS+indirect, state-machine matrices, reservation concurrency T-RES-01, media resilience), CI gates |
| [`TRACEABILITY.md`](TRACEABILITY.md) | Formal matrix: Requirement → Business Rule → Table → Endpoint → Permission → Test → Phase; consistency-check results |
| [`PRIVACY_COMPLIANCE.md`](PRIVACY_COMPLIANCE.md) | PDPA (Tanzania) implementation & operations checklist with LEGAL-VERIFY markers |
| [`MEDIA_PROVIDER_COMPARISON.md`](MEDIA_PROVIDER_COMPARISON.md) | D-2 decision input: 5 candidates × 9 axes, cost model (computed), sources — **no selection** |
| [`HOSTING_RESIDENCY_COMPARISON.md`](HOSTING_RESIDENCY_COMPARISON.md) | D-3 decision input: 4 options × 8 axes, portability confirmation, sources — **no selection** |
| [`REVIEW_RESPONSE.md`](REVIEW_RESPONSE.md) | Point-by-point response to the independent technical review: every change with problem/resolution/documents affected |
| [`CHANGELOG.md`](CHANGELOG.md) | Release history |

