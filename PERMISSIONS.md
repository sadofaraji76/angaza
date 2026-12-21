# PERMISSIONS.md — ANGAZA Consolidated Permission Matrix

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §4.4**

This is the **single source of truth** for RBAC. The API specification's
permission column, the `permissions`/`role_permissions` seed, the CI
permission-matrix test and the frontend authorization helpers must all match
this document (parity is CI-enforced; TESTING.md §3.7).

## 1. Audiences

| Audience | Who holds it | Token |
| --- | --- | --- |
| `platform` | Angaza staff (platform admins) | staff access token, `is_platform_admin` claim |
| `staff` | org/store staff users | staff access token + role claims |
| `customer` | registered customers (upgraded guests) | customer-audience token, store-scoped |
| `guest` | anonymous shoppers | guest identity token, store-scoped |

## 2. Roles and their permission sets

| Role (code) | Scope | Distinctive permissions |
| --- | --- | --- |
| `platform_admin` | platform | all below + `orgs:manage`, `plans:manage`, `platform:audit`, `platform:analytics` |
| `org_manager` | org | `stores:manage`, `hardware:manage`, `users:manage` (org scope), `org:audit:read`, `org:analytics:read`, `org:settings:manage`; every store permission **read-only** (`orders:read`, `catalog:read`, `analytics:read`) across the org's stores |
| `store_admin` | store | everything store-scoped except nothing — full store control: `catalog:read`, `catalog:manage`, `inventory:manage`, `cameras:manage`, `presets:manage`, `sessions:schedule`, `sessions:manage`, `queue:manage`, `sessions:pin`, `orders:read`, `payments:configure`, **`payments:confirm`**, `orders:fulfill`, `orders:cancel`, `orders:accept_postpaid`, `users:manage` (store scope), `settings:manage`, `audit:read`, `analytics:read` |
| `operator` | store | `sessions:manage` (own assigned sessions), `queue:manage`, `sessions:pin`, `cameras:control`, `orders:read` |
| `picker` | store | `picking:claim`, `picking:tick`, `orders:read` (picked orders), `orders:fulfill` (status transitions of picking/ready/dispatch/complete) |
| `customer` | store | `shop:browse`, `cart:manage-own`, `orders:create-own`, `orders:read-own`, `orders:cancel-own`, `payments:submit-own`, `queue:join` |
| `guest` | store | identical to `customer` (guests are first-class shoppers; D-6) |

Notes:

- **Operator assignment rule:** `sessions:manage` for operators applies only
  to sessions where `operator_user_id = caller.id`; store_admin holds it
  unconditionally (enforced in service, tested in T-RBAC).
- **Picker `orders:fulfill`** is limited to transitions O6–O10
  (STATE_MACHINES.md) on orders with an assigned/claimable picking task;
  the permission check plus the state-machine precondition jointly enforce
  this (a picker can never confirm a payment — different permission).
- **Org-manager multi-store access:** org-scoped role resolution walks
  `org_users` first; store permissions apply read-only across **all** stores
  of the org; org managers get staff listing per store through the same
  `users:manage` org scope (FR-RBAC-03).
- Payment confirmation (`payments:confirm`) is intentionally granted to
  `store_admin` **only** by default; an org manager does not confirm
  store payments (separation of duties: the org manager is not the
  cashier's supervisor in the MVP model). Custom role configuration is a
  Phase 7 platform feature (deferred — see DECISIONS ADR-012).

## 3. Endpoint-by-endpoint matrix

Legend — **Auth**: P=platform, S=staff, C=customer, G=guest(=customer
without account). Cross-tenant = 404 (BR-01). "own" = caller's resources
only. Every endpoint additionally requires the caller's tenant scope to
match the resource (server-side, always).

### 3.1 Auth & identity

| Endpoint | Method | Audience | Permission | Org scope | Store scope | Ownership check | Unauthorized → | Cross-tenant → |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| /auth/login | POST | 🌍 public | — | — | — | — | 401 | n/a |
| /auth/refresh | POST | cookie | — | — | — | chain match | 401 + chain revoke | n/a |
| /auth/logout | POST | S/C/G | — | — | — | chain match | 401 | n/a |
| /auth/customer-token | POST | 🌍 | — | — | store_slug | — | 429 rate limit | n/a |
| /auth/register-customer | POST | G | — | — | token store | own guest identity | 401 | n/a |
| /auth/me | GET | any authed | — | own | own | token claims | 401 | n/a |

### 3.2 Public storefront (guest/customer surface)

| Endpoint | Audience | Permission | Ownership | Cross-tenant |
| --- | --- | --- | --- | --- |
| GET /shop/stores/{slug} | 🌍 | none (public read of active stores) | — | inactive/unknown slug → 404 |
| GET /shop/stores/{slug}/products | 🌍 | none (active products) | — | 404 |
| GET /shop/products/{id} | 🌍 | none | — | 404 (composite FK + scope) |
| POST /shop/cart/items | G/C | `cart:manage-own` | own cart | 404 |
| PATCH/DELETE /shop/cart/items/{id} | G/C | `cart:manage-own` | own cart item | 404 |
| GET /shop/cart | G/C | `cart:manage-own` | own cart | 404 |
| POST /shop/cart/checkout | G/C | `orders:create-own` | own cart | 404 |
| GET /shop/orders · /{id} | G/C | `orders:read-own` | own order | 404 |
| POST /shop/orders/{id}/submit-payment | G/C | `payments:submit-own` | own order, prepaid | 404 |
| POST /shop/orders/{id}/cancel | G/C | `orders:cancel-own` | own order, allowed state | 404/409 |
| POST /shop/sessions/{id}/join | G/C | `queue:join` (public) | session of token's store | 404 |
| POST /shop/sessions/{id}/assist | G/C | `queue:join` | same store | 404/429 |
| GET /shop/sessions/{id}/queue-position | G/C | `queue:join` | own queue row | 404 |

### 3.3 Sessions, queue, cameras, pins (staff)

| Endpoint | Audience | Permission | Scope rule | Ownership check |
| --- | --- | --- | --- | --- |
| POST /admin/stores/{store_id}/sessions | S | `sessions:schedule` | staff of that store | store_users row |
| PATCH /admin/sessions/{id} | S | `sessions:manage` | store match; operator=caller if role operator | composite session→store |
| POST /admin/sessions/{id}/start · /end | S | `sessions:manage` | as above | as above |
| GET /admin/sessions/{id}/queue | S | `queue:manage` | store match | as above |
| POST /admin/sessions/{id}/queue/invite-next | S | `queue:manage` | store match | as above |
| POST /admin/sessions/{id}/queue/{qid}/invite | S | `queue:manage` | store match | as above |
| POST /admin/sessions/{id}/queue/{qid}/no-show | S | `queue:manage` | store match | as above |
| POST /admin/sessions/{id}/queue/close | S | `queue:manage` | store match | as above |
| POST /admin/sessions/{id}/cameras/{cam}/presets/{pid}/recall | S | `cameras:control` | store match (camera + session + preset) | composite FKs |
| POST /admin/sessions/{id}/cameras/{cam}/move | S | `cameras:control` | store match | composite FKs |
| POST /admin/sessions/{id}/pins | S | `sessions:pin` | store match; guest of that store | composite FKs |
| PATCH/DELETE /admin/sessions/{id}/pins/{pin_id} | S | `sessions:pin` | store match | as above |
| GET /admin/sessions/{id}/media-tokens | S | `sessions:manage` | store match | as above |

### 3.4 Catalog, inventory, channels, settings (staff)

| Endpoint | Audience | Permission | Scope rule |
| --- | --- | --- | --- |
| GET/POST /admin/stores/{id}/products · PATCH/DELETE /admin/products/{id} | S | `catalog:manage` | store match (product.store_id = path store / caller store) |
| GET/POST /admin/stores/{id}/categories · PATCH/DELETE /admin/categories/{id} | S | `catalog:manage` | store match |
| GET /admin/stores/{id}/inventory · PATCH /admin/inventory/{product_id} | S | `inventory:manage` | store match |
| GET/POST /admin/stores/{id}/cameras · PATCH/DELETE /admin/cameras/{id} | S | `cameras:manage` | store match |
| POST /admin/cameras/{id}/test | S | `cameras:manage` | store match |
| GET/POST /admin/cameras/{id}/presets · PATCH/DELETE /admin/presets/{id} | S | `cameras:manage` (presets grant implicit) | store match |
| GET/POST/PATCH/DELETE /admin/stores/{id}/payment-channels… | S | `payments:configure` | store match |
| GET/PATCH /admin/stores/{id}/settings | S | `settings:manage` | store match |

### 3.5 Orders, payments, fulfillment (staff)

| Endpoint | Audience | Permission | Scope & ownership |
| --- | --- | --- | --- |
| GET /admin/stores/{store_id}/orders | S | `orders:read` | store match |
| GET /admin/orders/{id} | S | `orders:read` | store match via composite FK |
| POST /admin/orders/{id}/confirm-payment | S | `payments:confirm` | store match |
| POST /admin/orders/{id}/reject-payment | S | `payments:confirm` | store match |
| POST /admin/orders/{id}/accept-postpaid | S | `orders:accept_postpaid` | store match, order `awaiting_acceptance` |
| POST /admin/orders/{id}/settle-postpaid | S | `payments:confirm` | store match, at handover (O9/O10) |
| POST /admin/orders/{id}/start-packing | S | `orders:fulfill` | store match |
| POST /admin/orders/{id}/mark-ready | S | `orders:fulfill` | store match |
| POST /admin/orders/{id}/dispatch | S | `orders:fulfill` | store match |
| POST /admin/orders/{id}/complete | S | `orders:fulfill` | store match |
| POST /admin/orders/{id}/cancel | S | `orders:cancel` | store match, reason required |
| GET /admin/stores/{store_id}/picking-tasks | S | `orders:fulfill` | store match |
| POST /admin/picking-tasks/{id}/claim | S | `picking:claim` | store match |
| POST /admin/picking-items/{id}/tick | S | `picking:tick` | store match |

### 3.6 Tenancy & staff management (org + platform)

| Endpoint | Audience | Permission | Scope rule |
| --- | --- | --- | --- |
| GET/POST /platform/orgs · PATCH /platform/orgs/{id} | P | `orgs:manage` | platform only |
| POST /platform/orgs/{id}/suspend | P | `orgs:manage` | platform only |
| GET/POST /admin/orgs/{id}/stores · PATCH /admin/stores/{id} | S | `stores:manage`, `hardware:manage` | org match (org_users row or platform) |
| GET/POST /admin/stores/{id}/users · POST /admin/stores/{id}/users/{uid}/roles | S | `users:manage` | store match; **role scope check: a store admin cannot grant org/platform roles** |
| GET/POST /admin/orgs/{id}/users · POST /admin/orgs/{id}/users/{uid}/roles | S | `users:manage` (org) | org match; org managers manage org-level staff |
| DELETE /admin/store-users/{id} · /admin/org-users/{id} | S | `users:manage` | matching scope |
| GET/POST/PATCH /platform/plans… | P | `plans:manage` | platform only |
| GET/POST /platform/orgs/{id}/subscription | P | `plans:manage` | platform only |
| GET /platform/usage | P | `plans:manage` | platform only |
| GET /admin/stores/{id}/analytics/dashboard | S | `analytics:read` | store match |
| GET /admin/orgs/{id}/analytics/dashboard | S | `analytics:read` | org match |
| GET /platform/analytics/overview | P | `platform:analytics` | platform only |
| GET /admin/audit-logs | S | `audit:read` | own store/org rows only; platform sees all |
| GET /healthz · /readyz | 🌍 | none | — |

**Role-grant guard rails:** staff with `users:manage` may only grant roles
whose `scope` is ≤ their own reach (store admin → store roles; org manager
→ store+org roles; platform → anything). Every grant/revoke audit-logged
(BR/FR-RBAC-04).

## 4. Frontend authorization boundaries (review §2 D-4 requirement)

- **Route guards** are derived from this same matrix via
  `packages/shared/permissions.ts` (generated from the permissions seed):
  each app route declares a required permission; the guard checks the
  token's role claims. UI gating is cosmetic — the server always enforces.
- **App separation** enforces audience boundaries physically:
  shopper-pwa (customer/guest tokens only) · operator/picker dashboards
  (staff tokens) · store-admin (staff, `settings:manage` routes) ·
  platform-admin (platform audience). No app embeds another audience's
  screens; deep links between apps are explicit and token-safe.
- **Shared UI components** (`packages/ui`) are permission-prop agnostic:
  they receive `can: PermissionMap` props from the app, never reading tokens
  themselves.
- **API client** (`packages/api-client`, generated) types every endpoint
  with its audience; apps can only import endpoints their build target
  allows (lint rule per app).

## 5. Changes vs v0.1.0 (review §4.4 gaps)

| Gap in v0.1.0 | v0.2.0 |
| --- | --- |
| Permission names appeared ad hoc across the API doc (`sessions:control_cameras` vs `cameras:control`) | Single catalog here; API spec references it verbatim; CI parity test |
| No org-level staff management endpoints | §3.6: `/admin/orgs/{id}/users`, org-manager multi-store read-only rules |
| Audience (staff vs customer vs platform) implicit | Explicit audience column for every endpoint |
| Picker could "fulfill" ambiguously (incl. confirm payments in the role list) | `orders:fulfill` narrowed to O6–O10 transitions; payment confirmation reserved to `payments:confirm` (store_admin) |
| Expected 401/403/404 per endpoint unspecified | Every row states unauthorized + cross-tenant responses |
