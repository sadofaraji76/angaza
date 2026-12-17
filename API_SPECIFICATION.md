# API_SPECIFICATION.md — ANGAZA API Specification

Version 0.2.0 · 2026-12-17 · API version: **v1** (`/api/v1`) · Status: **Revised per technical review §4.1, §4.5**

Interactive OpenAPI docs ship with the backend at `/docs` and
`/openapi.json` once Phase 1 lands; `packages/api-client` is generated from
that schema. This document is the human-readable contract the OpenAPI
annotations must match. Permissions and audiences are defined in
`PERMISSIONS.md` and referenced — not duplicated — here.

## 1. Conventions

- **Base URL:** `https://<host>/api/v1`
- **Versioning:** URL path (`/api/v1`). Breaking changes ⇒ `/api/v2` with a
  deprecation window (≥ 2 releases). Additive changes stay within v1.
- **Auth:** `Authorization: Bearer <access-token>` (staff 15 min; guest
  identity tokens per IDENTITY_DESIGN.md §3). Refresh tokens are opaque,
  stored in `HttpOnly; Secure; SameSite=Strict` cookies scoped to
  `/api/v1/auth`. **No token is ever sent in a URL or query string** (§7).
- **Ids:** UUIDv7 externally. Display Order IDs (`order_code`) follow
  approved **D-1**: `ANG-<store_code>-YYMM-XXXX` (e.g. `ANG-WAT-2612-0147`),
  read-only, unique per store per day, no customer/tenant info beyond the
  public store code.
- **Money:** `{"amount_minor": 2500, "currency": "TZS"}` (ADR-010).
- **Pagination:** cursor-based — `?limit=50&cursor=<opaque>`;
  `{items, next_cursor}`.
- **Timestamps:** ISO-8601 UTC; clients render EAT (`Africa/Dar_es_Salaam`).
- **Language:** `Accept-Language: sw|en`.
- **Idempotency:** `Idempotency-Key` honored on checkout, submit-payment,
  assist (join queue), order-code sequence generation.
- **Order/payment lifecycles:** every status in responses conforms to
  `STATE_MACHINES.md` — the order enum is `draft, pending_payment,
  awaiting_acceptance, confirmed, packing, ready_for_pickup, dispatched,
  completed, cancelled`; payment records carry `open_postpaid, submitted,
  confirmed, rejected, settled, void`.

## 2. Error model

```json
{
  "error": {
    "code": "ORDER_INVALID_TRANSITION",
    "message": "Cannot transition order from PENDING_PAYMENT to PACKING.",
    "request_id": "0194a2c1-7e8f-7a3b-9c2d-1e2f3a4b5c6d",
    "details": {"from": "PENDING_PAYMENT", "to": "PACKING"}
  }
}
```

| HTTP | Code | Meaning |
| --- | --- | --- |
| 400 | `VALIDATION_ERROR` | malformed input; field details |
| 401 | `AUTH_REQUIRED` / `AUTH_TOKEN_EXPIRED` / `AUTH_REUSE_DETECTED` | missing/expired/replayed token (reuse also revokes the chain) |
| 403 | `PERMISSION_DENIED` | authenticated, lacks permission (same-tenant) |
| 404 | `NOT_FOUND` | unknown resource **or cross-tenant** (BR-01) |
| 409 | `ORDER_INVALID_TRANSITION` · `STOCK_INSUFFICIENT` · `QUEUE_SLOT_HELD` · `PAYMENT_ATTEMPT_PENDING` · `DUPLICATE` | state/conflict |
| 402 | `SUBSCRIPTION_LIMIT_REACHED` | plan cap (with `details.limit`) |
| 429 | `RATE_LIMITED` | `Retry-After` header |
| 503 | `SERVICE_DEGRADED` | e.g. media layer down — catalog/ordering unaffected (NFR-03) |

New code semantics (review §4.1): `PAYMENT_ATTEMPT_PENDING` — a submitted
payment is already under review for this order (one live attempt, P2);
`STOCK_INSUFFICIENT` — atomic reservation failed (checkout or qty change).

## 3. Endpoints by module (v1)

Notation: 🔒 staff JWT · 🙋 customer/guest token · 🌍 public. Permission
names appear in brackets and are specified in `PERMISSIONS.md` §3.

### 3.1 Auth (`/auth`)

| Method & path | Actor | Purpose |
| --- | --- | --- |
| `POST /auth/login` | 🌍 | Staff login → access + refresh cookie (FR-IDN-02) |
| `POST /auth/refresh` | cookie | Rotate refresh; reuse detection revokes chain (IDENTITY §4) |
| `POST /auth/logout` | 🔒/🙋 | Revoke chain + session tickets + WS sockets |
| `POST /auth/customer-token` | 🌍 | `{store_slug}` → guest identity token (store-scoped; D-6/§4.2) |
| `POST /auth/register-customer` | 🙋 | Attach account (email/phone, unverified; D-6) |
| `GET /auth/me` | 🔒/🙋 | Identity, scopes, store bindings |
| `POST /auth/sessions/{id}/ticket` | 🙋 | Mint a session ticket (one active per session; IDENTITY §2) |

### 3.2 Storefront & cart (`/shop`) — customer/guest surface

| Method & path | Actor | Purpose |
| --- | --- | --- |
| `GET /shop/stores/{store_slug}` | 🌍 | Store profile, active sessions, active payment channels |
| `GET /shop/stores/{store_slug}/products` | 🌍 | Browse/search (`q`, `category_id`, cursor) |
| `GET /shop/stores/{store_slug}/sessions` | 🌍 | Scheduled + live public sessions |
| `GET /shop/products/{product_id}` | 🌍 | Product detail |
| `POST /shop/cart/items` | 🙋 [`cart:manage-own`] | Add item (cart exists without a session — IDENTITY §1) |
| `PATCH /shop/cart/items/{item_id}` | 🙋 | Change qty (optimistic `version`) |
| `DELETE /shop/cart/items/{item_id}` | 🙋 | Remove item |
| `GET /shop/cart` | 🙋 | Cart with totals |
| `POST /shop/cart/checkout` | 🙋 [`orders:create-own`] | Create order + reserve stock (D-5). Prepaid → `pending_payment`; postpaid → `awaiting_acceptance` (default) or `confirmed` (store setting) |

Checkout request/response (D-1 code, new statuses):

```http
POST /api/v1/shop/cart/checkout   (Idempotency-Key: c-7f3a)
{"fulfillment_mode": "pickup",
 "customer_name": "Amina Juma", "customer_phone": "+255 712 345 678",
 "channel_type": "lipa_namba", "notes": "Call at gate 2"}
→ 201
{"order": {"id": "0194…", "order_code": "ANG-WAT-2612-0147",
  "status": "PENDING_PAYMENT",
  "display_status": "AWAITING_PAYMENT_REFERENCE",
  "reservation_expires_at": "2026-12-17T12:00:00Z",
  "subtotal": {"amount_minor": 2500, "currency": "TZS"},
  "items": [{"product_id": "…", "name_snapshot": "Azam Cola 500ml", "qty": 2,
             "unit_price": {"amount_minor": 1250, "currency": "TZS"}}],
  "payment_channels": [{"id": "…", "channel_type": "lipa_namba",
                         "label": "Lipa Namba — CRDB 255722"}]}}
```

### 3.3 Live shopping — customer side

| Method & path | Actor | Purpose |
| --- | --- | --- |
| `POST /shop/sessions/{session_id}/join` | 🙋 [`queue:join`] | Join public session → participant row + session ticket + media token |
| `POST /shop/sessions/{session_id}/assist` | 🙋 [`queue:join`] | Request 1:1 (Idempotency-Key) |
| `GET /shop/sessions/{session_id}/queue-position` | 🙋 | Own position & ETA |
| `POST /shop/sessions/{session_id}/leave-queue` | 🙋 | Cancel assistance request |
| `GET /shop/orders` · `GET /shop/orders/{id}` | 🙋 [`orders:read-own`] | Own orders + tracking + display status |
| `POST /shop/orders/{id}/submit-payment` | 🙋 [`payments:submit-own`] | `{channel_type, reference, amount_minor}` → payment `submitted`; order stays `pending_payment` (P2). `409 PAYMENT_ATTEMPT_PENDING` if a live attempt exists; `429` past attempts/hour or max attempts |
| `POST /shop/orders/{id}/cancel` | 🙋 [`orders:cancel-own`] | Allowed states per STATE_MACHINES §2.2 |

### 3.4 Sessions, queue, cameras, pins (staff)

| Method & path | Actor | Purpose |
| --- | --- | --- |
| `POST /admin/stores/{store_id}/sessions` | 🔒 [`sessions:schedule`] | Schedule session |
| `GET /admin/stores/{store_id}/sessions` | 🔒 [`sessions:manage`] | List w/ filters |
| `PATCH /admin/sessions/{id}` | 🔒 [`sessions:manage`] | Edit/reschedule |
| `POST /admin/sessions/{id}/start` · `/end` | 🔒 [`sessions:manage`] | Lifecycle |
| `GET /admin/sessions/{id}/queue` | 🔒 [`queue:manage`] | Queue with waits |
| `POST /admin/sessions/{id}/queue/invite-next` | 🔒 [`queue:manage`] | Pop head |
| `POST /admin/sessions/{id}/queue/{qid}/invite` | 🔒 [`queue:manage`] | Invite specific |
| `POST /admin/sessions/{id}/queue/{qid}/no-show` | 🔒 [`queue:manage`] | Mark no-show |
| `POST /admin/sessions/{id}/queue/close` | 🔒 [`queue:manage`] | Stop intake |
| `POST /admin/sessions/{id}/cameras/{cam_id}/presets/{preset_id}/recall` | 🔒 [`cameras:control`] | Recall preset via provider |
| `POST /admin/sessions/{id}/cameras/{cam_id}/move` | 🔒 [`cameras:control`] | Ad-hoc move |
| `POST /admin/sessions/{id}/pins` | 🔒 [`sessions:pin`] | Pin product → cart upsert + `pin.created` |
| `PATCH` / `DELETE /admin/sessions/{id}/pins/{pin_id}` | 🔒 [`sessions:pin`] | Adjust/un-pin |
| `GET /admin/sessions/{id}/media-tokens` | 🔒 [`sessions:manage`] | Operator media tokens |

### 3.5 Catalog, inventory, channels, settings (staff)

As v0.1.0 §3.5 (products/categories/inventory/cameras/presets CRUD, camera
test), plus:

| Method & path | Actor | Purpose |
| --- | --- | --- |
| `GET/PATCH /admin/stores/{store_id}/settings` | 🔒 [`settings:manage`] | Read/patch `store_settings` incl. **`reservation_ttl_minutes`** (D-5), `postpaid_require_acceptance`, `payment_resubmit_max_attempts` |

### 3.6 Orders, payments, fulfillment (staff)

| Method & path | Actor | Purpose |
| --- | --- | --- |
| `GET /admin/stores/{store_id}/orders` | 🔒 [`orders:read`] | Filters: status, date, `order_code`, phone |
| `GET /admin/orders/{id}` | 🔒 [`orders:read`] | Detail: history, payments, reservations |
| `POST /admin/orders/{id}/confirm-payment` | 🔒 [`payments:confirm`] | P3 → payment `confirmed` + order → `confirmed` (O4, one transaction, idempotent) |
| `POST /admin/orders/{id}/reject-payment` | 🔒 [`payments:confirm`] | `{reason}` → payment `rejected`; **order stays `pending_payment`** (P6) |
| `POST /admin/orders/{id}/accept-postpaid` | 🔒 [`orders:accept_postpaid`] | O5: `awaiting_acceptance` → `confirmed` (locks reservation) |
| `POST /admin/orders/{id}/settle-postpaid` | 🔒 [`payments:confirm`] | P4 at handover; completes the order (called by O9/O10 flow) |
| `POST /admin/orders/{id}/start-packing` | 🔒 [`orders:fulfill`] | O6 → `packing` + picking task |
| `POST /admin/orders/{id}/mark-ready` | 🔒 [`orders:fulfill`] | O7 → `ready_for_pickup` |
| `POST /admin/orders/{id}/dispatch` | 🔒 [`orders:fulfill`] | O8 → `dispatched` |
| `POST /admin/orders/{id}/complete` | 🔒 [`orders:fulfill`] | O9/O10 → `completed` (auto-settles postpaid) |
| `POST /admin/orders/{id}/cancel` | 🔒 [`orders:cancel`] | `{reason}` — states per §2.2; voids a live payment attempt first |
| `GET /admin/stores/{store_id}/picking-tasks` | 🔒 [`orders:fulfill`] | Picker queue |
| `POST /admin/picking-tasks/{id}/claim` | 🔒 [`picking:claim`] | Claim task |
| `POST /admin/picking-items/{id}/tick` | 🔒 [`picking:tick`] | Mark item picked |

### 3.7 Tenancy, staff, subscriptions, analytics, audit

As v0.1.0 §3.7–3.8 with these consolidations (full matrix in
`PERMISSIONS.md` §3.6): org-level staff management
(`GET/POST /admin/orgs/{id}/users…`, `users:manage` org scope),
`GET/PATCH /admin/stores/{id}/settings`, platform plan/subscription/usage
endpoints, analytics dashboards, `GET /admin/audit-logs` (scope-filtered).

### 3.8 Media resilience endpoints (review §4.7)

| Method & path | Actor | Purpose |
| --- | --- | --- |
| `GET /shop/sessions/{id}/media-status` | 🙋 | Adaptive state: `ok` / `degraded (audio_only)` / `down (catalog fallback)` + reconnect hint |
| `POST /admin/media-sessions/{id}/end` | 🔒 [`sessions:manage`] | Operator force-ends a stream (audio-kill or outage) |
| `POST /shop/sessions/{id}/rejoin` | 🙋 | Re-issue ticket + media token after outage (server verifies participant + store scoping) |

## 4. Rate limits (BR-15)

| Surface | Limit |
| --- | --- |
| `POST /auth/login` | 5/min/IP |
| `POST /auth/customer-token` | 10/min/IP |
| `POST /shop/…/assist` | 5/min/guest |
| `POST /shop/cart/checkout` | 10/min/guest |
| `POST /shop/orders/{id}/submit-payment` | 3/order/hour + max attempts (`store_settings`) |
| WS connect | 30/min/token |
| WS frames (post-auth) | 20/s/connection (`4408 slow` close) |
| Default (authed) | 120/min/token |

## 5. OpenAPI & codegen contract

Unchanged: FastAPI annotations are the source of truth; TS client generated
in CI; schema-diff gate for breaking changes; error codes/event
types/permission codes are generated constants shared backend↔frontend.

## 6. Order & payment flow examples (match STATE_MACHINES.md)

### 6.1 Prepaid happy path

```
checkout ──▶ order PENDING_PAYMENT (payment: none, reservation active, exp 12:00)
customer submit-payment LN-88213409 ──▶ payment SUBMITTED (order still PENDING_PAYMENT)
staff confirm-payment ──▶ payment CONFIRMED + order CONFIRMED (one tx; stock committed)
staff start-packing ──▶ PACKING (picking task created)
picker ticks items ──▶ mark-ready ──▶ READY_FOR_PICKUP
staff complete ──▶ COMPLETED
```

### 6.2 Payment rejection keeps the order alive

```
customer submit-payment ──▶ payment SUBMITTED
staff reject-payment {"reason": "reference not found on statement"}
  ──▶ payment REJECTED; order REMAINS PENDING_PAYMENT
  ──▶ WS order.display_status_changed → "PAYMENT_REJECTED_RESUBMIT"
customer submits a new reference (attempts < max) ──▶ payment SUBMITTED (new record)
  ──▶ staff confirm ──▶ CONFIRMED
(if the reservation TTL elapses first, sweep auto-cancels — O16)
```

### 6.3 Postpaid (cash on pickup), default store setting

```
checkout COD ──▶ order AWAITING_ACCEPTANCE (payment record OPEN_POSTPAID; reservation active)
staff accept-postpaid ──▶ CONFIRMED (reservation locked — no expiry)
staff start-packing / mark-ready ──▶ … READY_FOR_PICKUP
staff complete ──▶ COMPLETED + payment SETTLED (one tx)
```

## 7. WebSocket protocol (v1) — revised authentication (review §4.5)

### 7.1 Connections & authentication

| Endpoint | Ticket/token required |
| --- | --- |
| `/ws/customer/{session_id}` | guest identity token **+ session ticket** (this session) |
| `/ws/operator` | staff access token (`queue:manage` or `sessions:pin`) |
| `/ws/picker` | staff access token (`orders:fulfill`) |
| `/ws/admin` | staff access token (`analytics:read`) |

**Authentication is by first message — never by query string** (URLs are
logged by proxies; review §4.5):

```
client connects  GET /ws/customer/{session_id}          (no token in URL)
server →  {"type":"auth_required"}
client → {"type":"auth","token":"<guest-token>","session_ticket":"<ticket>"}
server → {"type":"auth.ok","resume_from":42}   … or close 4401/4403/4415
```

- Cookies (`SameSite=Strict`) ride along for staff surfaces, but the auth
  frame is authoritative in all cases — one code path for browsers and
  non-browsers.
- Subscriptions are derived from token claims; a `subscribe` frame naming a
  resource outside the caller's tenant/store/ownership closes with `4403`.
- **Revocation:** logout, suspension, ticket revocation and store
  suspension push `auth.revoked` then close (connection registry keyed by
  identity/JTI across replicas via Redis `ctl:*` channels).
- **Replay protection:** `resume_from=<seq>` replays only the same
  identity's buffer; ticket of another guest ⇒ close `4403` (tested,
  TESTING §3.5).
- Heartbeats: server ping/25 s; drop silent > 60 s; reconnect per §7.2.

### 7.2 Envelope & recovery

Unchanged from v0.1.0 §7.2 (session_id, monotonic `seq` via Redis INCR,
bounded replay, `state.resync` → REST refetch).

### 7.3 Event catalog (v0.2.0 — new/revised types marked)

| Type | Recipients (authorized) | Payload |
| --- | --- | --- |
| `session.started` / `session.ended` | participants, operators | session summary |
| `queue.updated` | operators (`queue:manage`) | queue snapshot |
| `queue.position` | the guest (own row) | position, eta |
| `queue.invited` / `queue.no_show` | the guest / operators | invite expiry / customer ref |
| `pin.created` / `pin.updated` / `pin.removed` | the session's guests + operators | product snapshot, qty, note, `cart_version` |
| `cart.updated` | cart owner (guest/customer) + operator of that session | cart snapshot + `version` |
| `media.token` | session-ticket holders | camera_id, token, expires_at |
| `media.status` **(new)** | session parties | `ok`/`degraded`/`down`, active layer (ADR-013) |
| `camera.moved` / `camera.status` | operators | position / status |
| `order.created` | owning guest + operators + pickers of store | order summary |
| `order.status_changed` | owning guest + store staff audiences | order_id, order_code, from, to |
| `order.display_status_changed` **(new)** | owning guest | display string (STATE_MACHINES §6) |
| `payment.submitted` | operators holding `payments:confirm` | payment summary |
| `payment.confirmed` / `payment.rejected` / `payment.settled` | owning guest + store staff | payment id, status, reason? |
| `picking.task_created` / `picking.assigned` | pickers of store | task summary |
| `auth.revoked` **(new)** | the connection being revoked | reason |
| `notification.created` | recipient only | notification payload |
| `state.resync` | any | reason |

Every event names its authorized recipient set (review §5 check: "every
event has an authorized recipient"); delivery checks ownership at attach
time, not just at subscribe time (revocation mid-session is honored).

### 7.4 Pin → cart → order event flow (unchanged mechanics, updated states)

```
operator POST /admin/sessions/{id}/pins
  → cart upsert (snapshot) → publish pin.created + cart.updated
customer POST /shop/cart/checkout → order.created (PENDING_PAYMENT)
  → publish order.created + order.status_changed + order.display_status_changed
customer POST /shop/orders/{id}/submit-payment → payment.submitted (staff queue)
staff POST /admin/orders/{id}/confirm-payment → payment.confirmed + order.status_changed
  → picking.task_created
```

## 8. Not implemented in v1 (documented seams)

Unchanged: webhooks out, bulk multi-store endpoints, WS replay beyond 24 h.
Added: real push notifications (PWA push arrives Phase 6; provider decision
Phase 8), contact verification hooks (reserved columns only — D-6).
