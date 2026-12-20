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
