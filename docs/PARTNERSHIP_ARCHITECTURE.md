# Partnership Architecture — China–Tanzania–East Africa Corridor

Date: 2026-12-21
Status: Proposal (for review)
Owner: Angaza

## Purpose

This document maps the strategic partnership strategy to the Angaza platform architecture:
1. What is already in place
2. What needs to be added, in which stage
3. What decisions must be made before term sheet
4. What can be deferred

## Strategic context

See the partnership proposal (`PARTNERSHIP_PROPOSAL.md` — separate document, not in repo).

Angaza is establishing a US-based technology business with first commercial launch in
Tanzania and a structured expansion pathway into the East African Community. Through a
strategic partnership with a Chinese camera manufacturer, Angaza combines Chinese
manufacturing, stock financing and supply chain with its live-commerce software platform.

## What stays unchanged

- **Camera abstraction** — `SimulatedCameraProvider` / `HardwareCameraProvider` interface.
  Partner cameras plug in without touching core.
- **Multi-tenant isolation** — org/store scope via repository scoping + composite FKs.
- **Modular monolith** — 16 modules, API-first, REST + WebSockets.
- **Hardware-independent testing** — entire workflow testable with simulated cameras.
- **Multi-country data model** — `organizations.country`, `default_currency`, `timezone`,
  `default_locale` already exist.

## What needs to be added

### 1. Hardware Asset Registry (Stage 2 — primary addition)

| Item | Status |
|---|---|
| `HardwareAsset` model | Drafted (see below) |
| `hardware_assets` table | Migration `0005_hardware_assets` |
| Asset CRUD endpoints | Stage 2 |
| Financing terms / lifecycle | Stage 2 |

**Rationale.** Hardware becomes a first-class asset. The asset lifecycle
(`in_stock → in_transit → deployed → returned → retired`) is tracked separately from the
Camera (operational device). This lets Angaza track inventory, warranty, and financing
without conflating it with camera provisioning.

### 2. Device Provisioning Flow (Stage 2–3)

- Asset → Store assignment, Camera pairing
- Provisioning state machine
- See `docs/stage-2/DEVICE_PROVISIONING_PROPOSAL.md`

### 3. Partner Camera Integration (Stage 3)

- Implement `HardwareCameraProvider` for the partner's camera model
- Blocked by decision **D-2 (media provider)**

### 4. Per-Country Payment Config (Stage 5)

- Country config: currency, locale, payment_channels[]
- Store selects from its country's config (Tanzania: Lipa Namba / bank / PoD / PoP;
  Kenya: M-Pesa; etc.)

### 5. Partner / Reseller RBAC Tier (Stage 7)

- New roles: `partner_admin`, `partner_support`
- Existing roles: `platform_admin`, `org_manager`, `store_admin`, `operator`, `picker`, `guest`

### 6. Multi-Entity Billing (Stage 8)

- US entity invoices → Tanzania operation
- Multi-currency (USD / TZS / CNY)

### 7. Partner API (Stage 8)

- Order visibility, deployment visibility, warranty RMA flow

## Open decisions with deadline

| Decision | Deadline | Impact |
|---|---|---|
| **D-2** (media provider) | Before term sheet | Partner camera integration (`HardwareCameraProvider`) |
| **D-3** (hosting / data residency) | Before term sheet | PDPA TZ, EAC data laws, cross-border partner data flow |

## Stage mapping

| Stage | Partnership impact |
|---|---|
| **1 (current)** | No change — pilot runs with simulated cameras |
| **2** | **Add:** HardwareAsset registry, device provisioning, part of per-country config |
| **3** | **Add:** `HardwareCameraProvider` for partner cameras |
| **5** | **Add:** per-country payment channels |
| **7** | **Add:** partner RBAC tier |
| **8** | **Add:** multi-entity billing, partner API |

## Principles

1. **Keep the seams open** — design for multi-vendor, multi-country, multi-currency.
2. **Pilot with simulated cameras first** — do not block the Tanzania pilot on hardware choices.
3. **Decide D-2 and D-3 before term sheet** — these unlock partner integration.
4. **No regional exclusivity before proof** — Tanzania first; EAC phased per-country.

## Next steps

1. Review this document
2. Approve Stage 2 scope expansion (HardwareAsset + provisioning)
3. Set deadlines for D-2 and D-3
4. Begin Stage 2 planning
