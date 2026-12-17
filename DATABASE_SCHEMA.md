# DATABASE_SCHEMA.md — ANGAZA Entity-Relationship Design

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §4.3, §4.6**

PostgreSQL 16. Conventions: UUID v7 primary keys (app-side generated,
time-ordered), `timestamptz` (UTC) with EAT presentation, money as integer
minor units + `currency` (ADR-010), snake_case, named CHECK constraints so
migrations can alter them individually. Soft-delete (`deleted_at`) only where
noted (users). All tenant-owned tables carry `organization_id` NOT NULL (+
`store_id` NOT NULL where store-scoped) — ADR-002. Human Order ID per
approved D-1. Lifecycle enums mirror `STATE_MACHINES.md` **exactly** (single
source of truth for transitions).

## 1. Tenant-consistency strategy (review §4.3)

Two mechanisms work together — UUIDs alone are explicitly **not** tenant
isolation:

1. **Scoping columns + repository filtering** (ADR-002): every query through
   `TenantRepository` filters by the request's `TenantContext`
   (`organization_id`, `store_id` where applicable).
2. **Composite foreign keys for tenant consistency** (new in v0.2.0): every
   child→parent FK that crosses a tenant boundary is a **composite FK that
   includes `store_id`** (and `organization_id` where the parent is
   org-scoped), so the database itself rejects a child row pointing at
   another store's parent. Example: `order_items(product_id, store_id)`
   → `products(id, store_id)`. An order therefore **cannot reference
   another store's product, payment channel or picking record** — the review
   requirement is enforced by constraint, not convention.

Where the parent's PK is its `id` alone, the child declares both columns and
references `UNIQUE(id, store_id)` on the parent (unique index added for
exactly this purpose — standard Postgres pattern, cost: one extra index).

## 2. ERD (Mermaid)

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ STORES : owns
    ORGANIZATIONS ||--o{ ORG_USERS : "org-level staff"
    USERS ||--o{ ORG_USERS : "org-roles via"
    STORES ||--o{ STORE_USERS : staffs
    USERS ||--o{ STORE_USERS : holds-roles-in
    ROLES ||--o{ ROLE_PERMISSIONS : grants
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : granted-by
    ROLES ||--o{ STORE_USERS : assigned
    ROLES ||--o{ ORG_USERS : assigned
    ORGANIZATIONS ||--|| SUBSCRIPTIONS : has
    PLANS ||--o{ SUBSCRIPTIONS : instantiated-by
    ORGANIZATIONS ||--o{ USAGE_COUNTERS : meters
    STORES ||--o{ STORE_SETTINGS : "0..1 per store"
    STORES ||--o{ GUEST_IDENTITIES : "store-scoped guests"
    STORES ||--o{ CATEGORIES : has
    STORES ||--o{ PRODUCTS : sells
    CATEGORIES ||--o{ PRODUCTS : groups
    PRODUCTS ||--|| INVENTORY : "stock row"
    PRODUCTS ||--o{ STOCK_RESERVATIONS : reserved-by
    ORDERS ||--o{ STOCK_RESERVATIONS : holds
    STORES ||--o{ CAMERAS : has
    CAMERAS ||--o{ PRESETS : has
    STORES ||--o{ SHOPPING_SESSIONS : hosts
    USERS ||--o{ SHOPPING_SESSIONS : "operator of"
    SHOPPING_SESSIONS ||--o{ SESSION_PARTICIPANTS : has
    GUEST_IDENTITIES ||--o{ SESSION_PARTICIPANTS : joins-as
    GUEST_IDENTITIES ||--o{ SESSION_QUEUE : waits-in
    SHOPPING_SESSIONS ||--o{ SESSION_QUEUE : fills
    SHOPPING_SESSIONS ||--o{ MEDIA_SESSIONS : opens
    CAMERAS ||--o{ MEDIA_SESSIONS : streams
    SHOPPING_SESSIONS ||--o{ CARTS : "session carts"
    GUEST_IDENTITIES ||--o{ CARTS : owns
    CARTS ||--o{ CART_ITEMS : contains
    PRODUCTS ||--o{ CART_ITEMS : references
    SHOPPING_SESSIONS ||--o{ SESSION_PINS : creates
    PRODUCTS ||--o{ SESSION_PINS : pinned
    GUEST_IDENTITIES ||--o{ ORDERS : orders-as
    CARTS ||--o| ORDERS : "checkout origin"
    ORDERS ||--o{ ORDER_ITEMS : contains
    PRODUCTS ||--o{ ORDER_ITEMS : "snapshotted via composite FK"
    STORES ||--o{ PAYMENT_CHANNELS : "configured channels"
    ORDERS ||--o{ PAYMENTS : "0..n attempts"
    PAYMENT_CHANNELS ||--o{ PAYMENTS : "via composite FK"
    ORDERS ||--o{ ORDER_STATUS_HISTORY : logs
    ORDERS ||--|| PICKING_TASKS : "0..1"
    PICKING_TASKS ||--o{ PICKING_ITEMS : contains
    ORDER_ITEMS ||--o{ PICKING_ITEMS : "via composite FK"
    USERS ||--o{ REFRESH_TOKENS : rotates
    USERS ||--o{ NOTIFICATIONS : receives
    GUEST_IDENTITIES ||--o{ NOTIFICATIONS : receives
    ORGANIZATIONS ||--o{ AUDIT_LOGS : scopes
    SHOPPING_SESSIONS ||--o{ GUEST_SESSION_TICKETS : "authorizes (1 active/guest)"
    GUEST_IDENTITIES ||--o{ GUEST_SESSION_TICKETS : holds
    PRODUCTS ||--o{ INVENTORY_ADJUSTMENTS : "adjusted-in (ledger)"
    ORDERS ||--o{ INVENTORY_ADJUSTMENTS : "may motivate"
    USERS ||--o{ NOTIFICATION_PREFS : "has 0..1"
```

## 3. Enumerated values (mirror STATE_MACHINES.md)

| Enum | Values |
| --- | --- |
| `user_status` | `active`, `suspended`, `deleted` |
| `role_scope` | `store`, `org`, `platform` |
| `camera_provider_type` | `simulated`, `hardware` |
| `camera_status` | `online`, `offline`, `degraded`, `unconfigured` |
| `session_kind` | `public`, `one_on_one` |
| `session_status` | `scheduled`, `live`, `ended`, `cancelled` |
| `queue_status` | `waiting`, `invited`, `active`, `no_show`, `completed`, `cancelled_by_customer`, `cancelled_by_operator` |
| `participant_role` | `customer`, `operator`, `viewer` |
| `order_status` | `draft`, `pending_payment`, `awaiting_acceptance`, `confirmed`, `packing`, `ready_for_pickup`, `dispatched`, `completed`, `cancelled` |
| `payment_status` | `open_postpaid`, `submitted`, `confirmed`, `rejected`, `settled`, `void` |
| `fulfillment_mode` | `pickup`, `delivery` |
| `payment_channel_type` | `lipa_namba`, `bank_transfer`, `cash_on_delivery`, `cash_on_pickup` |
| `reservation_status` | `active`, `committed`, `released`, `expired` |
| `subscription_status` | `trial`, `active`, `past_due`, `suspended`, `cancelled` |
| `picking_status` | `unassigned`, `in_progress`, `picked`, `handed_over` |
| `media_session_status` | `active`, `ended`, `revoked` |

## 4. Tables (grouped by module)

### 4.1 Tenancy & identity

**`organizations`** — `id` PK, `name`, `slug` UNIQUE, `contact_email`,
`contact_phone`, `country` default `TZ`, `default_currency` default `TZS`,
`timezone` default `Africa/Dar_es_Salaam`, `default_locale` default `sw`,
`created_at`, `updated_at`.

**`stores`** — `id` PK, `organization_id` FK→organizations NOT NULL, `name`,
`slug` UNIQUE (platform-wide), `store_code` char(8) UNIQUE NOT NULL
(**D-1**: stable, human-readable store code used in Order IDs, e.g. `WAT`;
assigned at creation, immutable), `address`, `gps_lat`, `gps_lng`, `phone`,
`whatsapp`, `opening_hours` jsonb, `welcome_text`, `banner_url`,
`announcement`, `is_active`, `created_at`, `updated_at`.
UNIQUE indexes: `slug`, `store_code`; index FK.

**`users`** — `id` PK, `email` (nullable for phone-only customers), `phone`
(nullable), `full_name`, `password_hash` (nullable for customer-only
accounts), `status` user_status default `active`, `locale`,
`is_platform_admin` bool default false, `deleted_at` NULL, `created_at`,
`updated_at`. Partial unique indexes on `email`/`phone` where `deleted_at IS
NULL`; CHECK `email IS NOT NULL OR phone IS NOT NULL`.

**`org_users`** — `id` PK, `organization_id` FK NOT NULL, `user_id` FK NOT
NULL, `role_id` FK→roles (scope `org`) NOT NULL, `assigned_at`, `revoked_at`
NULL. UNIQUE `(organization_id, user_id, role_id)` where revoked_at IS NULL.

**`store_users`** — `id` PK, `store_id` FK→stores NOT NULL, `user_id` FK NOT
NULL, `role_id` FK→roles (scope `store`) NOT NULL, `assigned_at`,
`revoked_at` NULL. UNIQUE `(store_id, user_id, role_id)` where revoked_at IS
NULL.

**`store_settings`** — `store_id` PK·FK→stores (0..1 row), plus configurable
business settings (review §4.6: "configurable, never hardcoded"):
`reservation_ttl_minutes` int NOT NULL default 120 (CHECK > 0),
`postpaid_require_acceptance` bool NOT NULL default true,
`payment_resubmit_max_attempts` int NOT NULL default 3 (CHECK > 0),
`queue_max_waiting` int default 25, `queue_no_show_expiry_minutes` int
default 3, `guest_token_ttl_minutes` int default 240,
`updated_at`. Values editable by store_admin (`settings:manage`,
PERMISSIONS.md); platform-default seed rows applied at store creation.

### 4.2 Authentication token persistence (review §4.3 gap fix)

**`refresh_tokens`** — `id` PK, `user_id` FK→users NOT NULL, `token_hash`
bytea UNIQUE NOT NULL (SHA-256 of the opaque token; the raw token exists only
in the HttpOnly cookie), `parent_id` FK→refresh_tokens NULL (rotation chain),
`status` (`active`/`rotated`/`revoked`) default `active`, `created_at`,
`expires_at` NOT NULL, `rotated_at` NULL, `revoked_at` NULL,
`revoked_reason` NULL (`logout`/`reuse_detected`/`admin`/`suspension`),
`replaced_by_id` FK NULL, `ip` NULL, `user_agent` NULL.
Indexes: `(user_id, status)`; partial index on `expires_at` where status =
`active` (sweep). **Rotation & reuse detection** (ADR-011): presenting a
`rotated`/`revoked` token revokes the whole chain (`parent_id` walk) —
reuse detection event is audit-logged (`auth.refresh_reuse_detected`).

**`guest_identities`** — `id` PK (this is the `customer_ref` used across
carts/orders/sessions), `store_id` FK→stores NOT NULL (store-scoped guest
identity — IDENTITY_DESIGN.md §2), `user_id` FK→users NULL (set on account
upgrade; one-way), `display_label` NULL, `created_at`, `last_seen_at`,
`expires_at` NOT NULL (rolling, store setting `guest_token_ttl_minutes`),
`revoked_at` NULL, `revoked_reason` NULL (`abuse`/`store_suspension`/
`rotation`). Index `(store_id, expires_at)` (sweep); partial unique
`(store_id, user_id)` where user_id IS NOT NULL AND revoked_at IS NULL
(prevents binding the same account twice in one store).
**The guest identity row is the customer identity; the bearer token is only a
short-lived proof of holding it** (IDENTITY_DESIGN.md).

**`guest_session_tickets`** — short-lived authorization tickets binding a
guest (or user) to **one live session** for media/join purposes:
`id` PK, `session_id` FK→shopping_sessions NOT NULL, `guest_identity_id`
FK→guest_identities NOT NULL, `user_id` FK NULL, `kind` (`viewer`/`active`),
`token_hash` bytea UNIQUE NOT NULL, `status` (`active`/`used`/`revoked`/
`expired`), `issued_at`, `expires_at` NOT NULL (short TTL, default 10 min,
app config `media.ticket_ttl_minutes`), `revoked_at` NULL.
Index `(session_id, status)`; partial unique `(session_id, guest_identity_id)`
where status = `active` (one active ticket per guest per session).
**This resolves the "session-scoped token" contradiction** (review §4.2):
the *identity* is store-scoped; *session authorization* is a revocable,
short-lived ticket on top of it.

### 4.3 RBAC

**`roles`** — `id` PK, `code` UNIQUE (e.g. `operator`, `picker`,
`store_admin`, `org_manager`), `name`, `scope` role_scope, `is_system` bool
default false (system roles protected from edit/delete), `created_at`.

**`permissions`** — `id` PK, `code` UNIQUE (full catalog:
`PERMISSIONS.md`), `description`, `created_at`.

**`role_permissions`** — `role_id` FK→roles, `permission_id` FK→permissions,
PK(`role_id`, `permission_id`). The `permissions` table is seeded from
`PERMISSIONS.md` (CI parity test: matrix file ↔ seed).

### 4.4 Catalog & inventory

**`categories`** — `id` PK, `store_id` FK→stores NOT NULL, `parent_id`
FK→categories NULL, `depth` smallint CHECK BETWEEN 1 AND 2 **[A-03]**,
`name`, `slug`, `position` int, `created_at`, `updated_at`.
UNIQUE `(store_id, slug)`; index FK; `UNIQUE(id, store_id)` (composite
child FK support, §1).

**`products`** — `id` PK, `store_id` FK→stores NOT NULL, `category_id` FK
NULL, `sku` text, `name_sw`, `name_en`, `description_sw` NULL,
`description_en` NULL, `unit` (e.g. `piece`, `kg`), `image_url` NULL,
`price_minor` bigint CHECK ≥ 0, `currency` char(3) default `TZS`, `tax_mode`
(`inclusive`/`exclusive`, default `inclusive`), `shelf_location` free text
**[A-10]**, `is_active` bool default true, `is_live_pinnable` bool default
true (FR-CAT-04), `low_stock_threshold` int default 5, `created_at`,
`updated_at`. UNIQUE `(store_id, sku)`; `UNIQUE(id, store_id)` (composite
child FKs, §1); index `(store_id, is_active)` for storefront lists.

**`inventory`** — `product_id` PK·FK→products, `store_id` FK NOT NULL
(denormalized, must equal product's store — enforced by composite FK
`(product_id, store_id)` → `products(id, store_id)`), `on_hand` int CHECK ≥ 0,
`reserved` int CHECK ≥ 0, CHECK `on_hand >= reserved`, `updated_at`.

**`stock_reservations`** (new — D-5) — `id` PK, `order_id` FK→orders NOT
NULL, `order_item_id` FK→order_items NOT NULL, `product_id` FK NOT NULL,
`store_id` FK NOT NULL, `organization_id` FK NOT NULL, `status`
reservation_status default `active`, `qty` int CHECK > 0, `expires_at`
timestamptz NULL (**NULL only when locked** — CHECK `status <> 'active' OR
expires_at IS NOT NULL`), `created_at`, `locked_at` NULL, `committed_at` NULL,
`released_at` NULL, `expired_at` NULL.
UNIQUE `(order_item_id)` (one reservation per item);
composite FK `(product_id, store_id)` → `products(id, store_id)` (an order
cannot reserve another store's product); index `(store_id, status,
expires_at)` — the expiry sweep's access path; partial index on `expires_at`
where status = `active`.

The **reservation lifecycle** (reserve → lock → commit → release → expire →
restock adjustment) is specified in STATE_MACHINES.md §4; all six operations
are idempotent (guarded status updates) per review §4.6.

**`inventory_adjustments`** (new) — append-only ledger for every `on_hand`
mutation: `id` PK, `store_id`, `product_id`, `delta` int (signed), `reason`
(`reservation_commit`, `cancel_restock`, `manual_adjustment`, `initial`),
`actor_user_id` FK NULL, `order_id` FK NULL, `created_at`. Index
`(store_id, product_id, created_at)`. Manual adjustments require
`inventory:manage` and are audit-logged. (Reservation expiry only decrements
`reserved`, so it writes no ledger row; commits/restocks do.)

### 4.5 Cameras & presets

**`cameras`** — `id` PK, `store_id` FK→stores NOT NULL, `label`,
`location_desc`, `shelf_zone` (tag), `provider_type` camera_provider_type
default `simulated`, `status` camera_status default `unconfigured`,
`position_payload` jsonb NULL (provider-specific current position),
`credentials_encrypted` bytea NULL (hardware only; never exposed,
FR-CAM-05), `last_health_at` NULL, `created_at`, `updated_at`.
`UNIQUE(id, store_id)` (composite child FKs from `media_sessions`); index
FK.

**`presets`** — `id` PK, `camera_id` FK→cameras NOT NULL, `store_id` FK NOT
NULL (carried; composite FK `(camera_id, store_id)` →
`cameras(id, store_id)`), `label`, `shelf_zone`, `position_payload` jsonb
NOT NULL, `created_at`. UNIQUE `(camera_id, label)`; index FK. Presets are
per camera; `shelf_zone` links presets across a store's cameras (C-5
resolution).

### 4.6 Live shopping

**`shopping_sessions`** — `id` PK, `store_id` FK→stores NOT NULL,
`organization_id` FK→organizations NOT NULL (denormalized for org-level
queries; composite FK `(store_id, organization_id)` →
`stores(id, organization_id)`), `kind` session_kind, `status`
session_status default `scheduled`, `title` NULL, `operator_user_id`
FK→users NULL (assigned operator), `scheduled_start`, `started_at` NULL,
`ended_at` NULL, `external_origin` jsonb NULL (social-commerce hook,
FR-FUT-02), `created_by` FK→users, `created_at`, `updated_at`.
`UNIQUE(id, store_id)` (composite parent for participants/queue/media);
index `(store_id, status, scheduled_start)` (storefront); FK indexes.

**`session_participants`** — `id` PK, `session_id` FK NOT NULL, `store_id` FK
NOT NULL (carried; composite FK `(session_id, store_id)` →
`shopping_sessions(id, store_id)`), `guest_identity_id` FK→guest_identities
NULL, `user_id` FK NULL (staff), `role` participant_role, `joined_at`,
`left_at` NULL. Partial unique active `(session_id, guest_identity_id)` and
`(session_id, user_id)` where `left_at IS NULL`.

**`session_queue`** — `id` PK, `session_id` FK→shopping_sessions NOT NULL,
`store_id` FK NOT NULL (carried; composite FK `(session_id, store_id)` →
`shopping_sessions(id, store_id)`), `guest_identity_id` FK→
guest_identities NOT NULL, `user_id` FK→users NULL, `status` queue_status
default `waiting`, `priority` int default 0, `enqueued_at`, `invited_at`
NULL, `activated_at` NULL, `closed_at` NULL. Partial unique
`(session_id, guest_identity_id)` where status IN (`waiting`, `invited`)
(one active slot per guest — BR-04/R-04); index `(session_id, status,
enqueued_at)` (the pop query).

### 4.7 Media

**`media_sessions`** — `id` PK, `shopping_session_id` FK NOT NULL,
`camera_id` FK NOT NULL, `store_id` FK NOT NULL, `status`
media_session_status default `active`, `provider` text NOT NULL
(**abstract label**, e.g. `simulated` — the concrete vendor adapter is
configuration, not schema; D-2 remains open), `provider_room_id` text NULL,
`simulcast_layers` jsonb NULL (adaptive-bitrate config, ARCHITECTURE.md §7),
`minutes_billed` numeric NULL (per-store usage measurement, review §4.7),
`token_jti` UUID NOT NULL, `expires_at` NOT NULL, `revoked_at` NULL,
`created_at`. Composite FKs `(shopping_session_id, store_id)`, `(camera_id,
store_id)`; partial unique `token_jti`; index `(store_id, created_at)`
(usage reporting).

### 4.8 Carts & pins

**`carts`** — `id` PK, `store_id` FK NOT NULL, `session_id` FK NULL (a cart
may exist with **no** session — pure browsing; review §4.2),
`guest_identity_id` FK NOT NULL, `user_id` FK NULL, `status`
(`active`/`converted`/`abandoned`), `version` int default 1, `created_at`,
`updated_at`. Partial unique `(store_id, guest_identity_id)` where status =
`active`.

**`cart_items`** — `id` PK, `cart_id` FK→carts NOT NULL, `product_id` FK NOT
NULL, `store_id` FK NOT NULL (carried; composite FK `(product_id, store_id)`
→ `products(id, store_id)` — a cart cannot hold another store's product),
`qty` int CHECK > 0, `unit_price_minor` bigint CHECK ≥ 0 (snapshot at add),
`currency` char(3), `added_via` (`pin`/`browse`), `pinned_at` NULL,
`created_at`, `updated_at`. UNIQUE `(cart_id, product_id)`; index FK.

**`session_pins`** — `id` PK, `session_id` FK→shopping_sessions NOT NULL,
`store_id` FK NOT NULL (carried; composite FK), `guest_identity_id` FK→
guest_identities NOT NULL, `product_id` FK NOT NULL (composite FK
`(product_id, store_id)` → `products(id, store_id)` — pins must belong to
the session's store, BR-08), `qty` int CHECK > 0, `note` NULL, `pinned_by`
FK→users (operator) NOT NULL, `created_at`. UNIQUE `(session_id,
guest_identity_id, product_id)` (idempotent pin); index
`(session_id, created_at)`.

### 4.9 Orders

**`orders`** — `id` PK, `store_id` FK NOT NULL, `organization_id` FK NOT
NULL, `order_code` text UNIQUE NOT NULL (**D-1**: `ANG-<store_code>-YYMM-XXXX`,
e.g. `ANG-WAT-2612-0147`; `store_code` is the immutable `stores.store_code`),
`order_date` date NOT NULL (EAT), `seq` int NOT NULL, `guest_identity_id`
FK→guest_identities NULL, `user_id` FK NULL, `customer_name`,
`customer_phone` NOT NULL, `customer_phone_verified` bool NOT NULL default
false (**D-6**: unverified phone is never proof of identity — surfaced to
staff UIs, never used for access decisions), `fulfillment_mode`
fulfillment_mode NOT NULL, `delivery_address` NULL, `status` order_status
NOT NULL default `pending_payment`, `subtotal_minor` bigint CHECK ≥ 0,
`currency` char(3), `channel_snapshot` jsonb, `cart_id` FK NULL, `notes`
NULL, `cancel_reason` NULL, `created_by` (user id or `guest:<guest_identity_id>`),
`created_at`, `updated_at`.
UNIQUE `(store_id, order_date, seq)` (the D-1 sequence — concurrency-safe via
`INSERT … ON CONFLICT` retry loop; ADR-005); indexes
`(store_id, status, created_at)`, `(store_id, order_code)`,
`(guest_identity_id)`. `UNIQUE(id, store_id)` for child composite FKs.

**`order_items`** — `id` PK, `order_id` FK NOT NULL, `product_id` FK NULL,
`store_id` FK NOT NULL (carried for composite FK), `name_snapshot`,
`unit_snapshot`, `sku_snapshot`, `qty` CHECK > 0, `unit_price_minor` CHECK ≥ 0,
`line_total_minor` CHECK ≥ 0, `currency`, `created_at`.
CHECK `line_total_minor = qty * unit_price_minor`;
**composite FK `(product_id, store_id)` → `products(id, store_id)`** —
database-level guarantee that an order cannot reference another store's
product (review §4.3); index `(order_id)`; `UNIQUE(id, order_id)` for child
composite FKs.

**`order_status_history`** — `id` PK, `order_id` FK→orders NOT NULL,
`store_id` FK NOT NULL (carried; composite FK `(order_id, store_id)` →
`orders(id, store_id)`), `from_status` order_status NULL (NULL for
creation), `to_status` order_status NOT NULL, `actor_type`
(`customer`/`staff`/`system`) NOT NULL, `actor_user_id` FK→users NULL,
`guest_identity_id` FK→guest_identities NULL, `note` NULL, `created_at`.
Index `(order_id, created_at)`; **append-only** (no update paths);
CHECK `from_status <> 'draft' OR to_status IN ('pending_payment',
'awaiting_acceptance', 'confirmed')`.

### 4.10 Payments

**`payment_channels`** — `id` PK, `store_id` FK→stores NOT NULL,
`channel_type` payment_channel_type NOT NULL, `label` (e.g. "Lipa Namba —
CRDB 255722"), `details` jsonb (account name/number, bank, instructions),
`is_active` bool default true, `sort_order` int default 0, `created_at`,
`updated_at`. `UNIQUE(id, store_id)` (composite FK target from payments);
index FK. Several channels of the same type per store are allowed (multiple
Lipa Namba lines).

**`payments`** — `id` PK, `order_id` FK NOT NULL, `store_id` FK NOT NULL
(carried), `payment_channel_id` FK NULL, `channel_type`
payment_channel_type NOT NULL, `status` payment_status NOT NULL,
`reference` text NULL, `amount_minor` bigint CHECK ≥ 0, `currency` char(3),
`attempts` int default 1, `submitted_at` NULL, `confirmed_at` NULL,
`rejected_at` NULL, `reject_reason` NULL, `settled_at` NULL,
`voided_at` NULL, `confirmed_by` FK→users NULL, `created_at`, `updated_at`.
**Composite FKs:** `(order_id, store_id)` → `orders(id, store_id)`;
`(payment_channel_id, store_id)` → `payment_channels(id, store_id)` — an
order can never be paid via another store's channel (review §4.3).
CHECK (`channel_type IN ('cash_on_delivery','cash_on_pickup') AND reference
IS NULL` OR `channel_type IN ('lipa_namba','bank_transfer') AND reference IS
NOT NULL`); partial unique index on `(order_id)` where status IN
(`open_postpaid`, `submitted`) — **at most one live payment attempt per
order** (STATE_MACHINES.md §3); partial index `(status)` where status =
`submitted` (staff verification queue).

### 4.11 Fulfillment

**`picking_tasks`** — `id` PK, `order_id` FK UNIQUE NOT NULL, `store_id` FK
NOT NULL (carried; **composite FK `(order_id, store_id)` → `orders(id,
store_id)`** — a picking task can never reference another store's order),
`status` picking_status default `unassigned`, `assigned_to` FK→users NULL,
`assigned_at` NULL, `started_at` NULL, `completed_at` NULL, `created_at`.
Index `(store_id, status)`.

**`picking_items`** — `id` PK, `picking_task_id` FK NOT NULL,
`order_item_id` FK NOT NULL, `store_id` FK NOT NULL (carried; composite FKs
to both parents), `qty_to_pick` CHECK > 0, `qty_picked` int default 0 CHECK
BETWEEN 0 AND qty_to_pick, `picked_at` NULL, `status` (`pending`/`picked`),
`created_at`, `updated_at`. UNIQUE `(picking_task_id, order_item_id)`.

### 4.12 Notifications, subscriptions, audit, usage

**`notifications`** — `id` PK, `store_id` FK→stores NOT NULL, `user_id`
FK→users NULL **or** `guest_identity_id` FK→guest_identities NULL (guests
receive order-status notifications too); CHECK exactly one recipient set,
`type` (e.g. `order.payment_submitted`, `queue.invited`), `payload` jsonb,
`read_at` NULL, `created_at`. Indexes `(user_id, read_at)`,
`(guest_identity_id, read_at)`, `(store_id, created_at)`.

**`notification_prefs`** — `id` PK, `user_id` FK→users UNIQUE NOT NULL,
`prefs` jsonb (per-type on/off), `updated_at`.

**`plans`** — `id` PK, `code` UNIQUE (e.g. `starter`, `growth`), `name`,
`max_stores` int, `max_users_per_store` int, `max_concurrent_sessions` int,
`max_cameras` int, `session_minutes_month` int, `price_minor` bigint,
`currency` char(3), `is_active` bool default true, `created_at`,
`updated_at`.

**`subscriptions`** — `id` PK, `organization_id` FK→organizations UNIQUE
NOT NULL, `plan_id` FK→plans NOT NULL, `status` subscription_status default
`trial`, `trial_ends_at` NULL, `current_period_start` NULL,
`current_period_end` NULL, `suspended_at` NULL, `created_at`, `updated_at`.
Index `(status, current_period_end)` (dunning checks).

**`usage_counters`** — `id` PK, `subscription_id` FK→subscriptions NOT
NULL, `period_start` date NOT NULL, `metric` (`session_minutes`, `orders`,
`active_users`, `media_minutes`) NOT NULL, `value` bigint default 0,
`updated_at`. UNIQUE `(subscription_id, period_start, metric)`.

**`audit_logs`** — `id` PK, `organization_id` FK→organizations NULL
(platform actions may be org-less), `store_id` FK→stores NULL,
`actor_user_id` FK→users NULL, `actor_type` (`user`/`system`/`customer`),
`action` text NOT NULL (e.g. `payment.confirmed`, `role.granted`,
`auth.refresh_reuse_detected`), `target_type` text NULL, `target_id` UUID
NULL, `before` jsonb NULL, `after` jsonb NULL, `request_id` UUID NULL,
`ip` NULL, `created_at`. Indexes `(organization_id, created_at)`,
`(actor_user_id, created_at)`, `(action, created_at)`, `(target_type,
target_id)`. **Append-only:** no UPDATE/DELETE grants for the app role;
retention 3 y (NFR-06).

## 5. Table-by-table ownership matrix (review §4.3 mandatory)

Legend: **Org** = `organization_id` NOT NULL column; **Store** = `store_id`
NOT NULL column; \* = denormalized from parent scope and enforced equal via
composite FK; **Scope** = repository access scope; **Retention** (NFR-06,
PRIVACY_COMPLIANCE.md §5).

| Table | Org | Store | Key composite FKs (tenant consistency) | Unique constraints | Scope / access | Retention |
| --- | :-: | :-: | --- | --- | --- | --- |
| organizations | — (tenant root) | — | — | slug | platform | life of org + 7y fiscal |
| stores | ✔ | — | — | slug; store_code | org-scope staff; public read of active profile | life of org |
| users | — | — | — | email, phone (partial, not deleted) | own row + platform + staff-mgmt perm | anonymize on delete (BR-16) |
| org_users | ✔ | — | — | (org,user,role) partial | org-scope mgmt | revoked rows 3y |
| store_users | ✔* | ✔ | — | (store,user,role) partial | store-scope mgmt | revoked rows 3y |
| roles / permissions / role_permissions | — | — | — | code | platform-managed, read by all | system |
| store_settings | ✔* | ✔ | PK=store_id | 1 row/store | store-scope `settings:manage` | life of store |
| refresh_tokens | — | — | — | token_hash | owner only (server-side) | purge after expiry+30d |
| guest_identities | ✔* | ✔ | — | (store,user) partial | owner via token; store staff read (pseudonymous) | purge 90d after expiry/revocation |
| guest_session_tickets | ✔* | ✔ | (session,store) | token_hash; 1 active/(session,guest) | owner via token | purge after expiry+7d |
| categories | ✔* | ✔ | (parent,store) | (store, slug) | store-scope `catalog:manage`; public read | life of store |
| products | ✔* | ✔ | UNIQUE(id,store) | (store, sku) | store-scope; public read active | life of store (soft-inactivate) |
| inventory | ✔* | ✔ | (product,store)→products | PK=product_id | store-scope `inventory:manage` | life of product |
| inventory_adjustments | ✔* | ✔ | (product,store); (order,store) | — | store-scope audit | 7y fiscal |
| stock_reservations | ✔ | ✔ | (product,store); (order,store); UNIQUE(order_item) | UNIQUE(order_item_id) | internal service only | 90d after terminal status |
| cameras | ✔* | ✔ | UNIQUE(id,store) | — | store-scope `cameras:manage` | life of store |
| presets | ✔* | ✔ | (camera,store) | (camera,label) | store-scope | life of camera |
| shopping_sessions | ✔ | ✔ | UNIQUE(id,store) | — | store staff; public read (public sessions only) | metadata 1y |
| session_participants | ✔* | ✔ | (session,store) | active (session,identity) | service; staff read | 1y |
| session_queue | ✔* | ✔ | (session,store) | 1 waiting/invited per (session,guest) | service; staff read | 1y |
| media_sessions | ✔* | ✔ | (session,store); (camera,store) | token_jti partial | service only | 1y (usage) |
| carts | ✔* | ✔ | (session,store) nullable | 1 active per (store,guest) | owner via guest token | purge 30d after abandoned |
| cart_items | ✔* | ✔ | (product,store)→products | (cart,product) | owner via guest token | with cart |
| session_pins | ✔* | ✔ | (product,store); (session,store) | (session,guest,product) | session parties | 1y |
| orders | ✔ | ✔ | UNIQUE(id,store) | (store,order_date,seq); order_code | customer-own; store-scope `orders:read` | 7y fiscal (tax) |
| order_items | ✔* | ✔ | **(product,store)→products**; (id,order) | — | with order | with order |
| order_status_history | ✔* | ✔ | (order,store) | — | with order | with order |
| payment_channels | ✔* | ✔ | UNIQUE(id,store) | — | store-scope `payments:configure`; public read active | life of store |
| payments | ✔* | ✔ | **(payment_channel,store); (order,store)→orders** | 1 live attempt/order (partial) | with order + `payments:confirm` | 7y fiscal |
| picking_tasks | ✔* | ✔ | **(order,store)→orders** | UNIQUE(order_id) | store-scope `orders:fulfill` | with order |
| picking_items | ✔* | ✔ | (task,store); (order_item,store) | (task,order_item) | with task | with task |
| notifications | ✔* | ✔ | (user / guest recipient) | — | recipient only | 90d read, purge 180d |
| notification_prefs | — | — | — | UNIQUE(user_id) | owner | life of user |
| plans | — | — | — | code | platform | system |
| subscriptions | ✔ | — | — | UNIQUE(organization_id) | platform; org-scope read | 7y |
| usage_counters | ✔ | — | — | (subscription,period,metric) | platform; org read | 24 rolling months |
| audit_logs | ✔ nullable | ✔ nullable | — | — | `audit:read`; append-only | 3y |

**Review §4.3 checklist — verified:** refresh-token persistence with
rotation/revocation chain — ✔ (`refresh_tokens` §4.2); order→product
cross-store impossible — ✔ (composite FK on `order_items`);
order→payment-channel cross-store impossible — ✔ (composite FK on
`payments`); picking→order cross-store impossible — ✔ (composite FK on
`picking_tasks`); UUIDs not relied on for isolation — ✔ (scoping + composite
FKs; UUIDs only prevent *enumeration*). Cross-tenant tests (REST, WS,
indirect): TESTING.md §3.2.

## 6. Migrations strategy

Unchanged from v0.1.0: one Alembic chain; the migration review checklist now
includes "new tenant table ⇒ org/store columns + composite FKs where it
references store-scoped parents"; CI runs upgrade head → suites → downgrade
base; seed script idempotent.

## 7. Snapshot & integrity summary

| Integrity rule | Enforcement |
| --- | --- |
| Price/name never drift after order | `order_items` snapshot columns + `line_total` CHECK; product FK nullable-but-composite-scoped |
| No oversell | atomic conditional UPDATE on `inventory.reserved` + CHECKs + `stock_reservations` (STATE_MACHINES §5) |
| Reservation never indefinite | CHECK `status <> 'active' OR expires_at IS NOT NULL`; lock is an explicit, audited step |
| One live payment attempt per order | partial unique index on `payments(order_id)` |
| Payment/channel type consistency | CHECK on `reference` NULL-ness per channel type |
| Cross-store references impossible | composite FKs on order_items, payments, picking_tasks, cart_items, reservations, media_sessions |
| One active queue slot | partial unique `session_queue` |
| Order transition validity | service state machine (STATE_MACHINES.md) + append-only history |
| Order ID uniqueness under concurrency | `UNIQUE(store_id, order_date, seq)` + retry-on-conflict loop (ADR-005) |
| Audit immutability | no UPDATE/DELETE grants; append-only code paths |
| Unverified phone ≠ identity | `customer_phone_verified` flag, default false, surfaced everywhere (D-6) |
