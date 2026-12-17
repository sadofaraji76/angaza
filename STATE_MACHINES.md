# STATE_MACHINES.md — ANGAZA Order & Payment Lifecycle Specification

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §4.1**
**This document is the single authoritative definition of the order and
payment lifecycles.** `REQUIREMENTS.md` §6, `DATABASE_SCHEMA.md` enums,
`API_SPECIFICATION.md` examples and `TESTING.md` suites all defer to it.

## 1. Design principle: two independent machines

The v0.1.0 package mixed payment concepts into the order status
(`PAYMENT_SUBMITTED`, `PAYMENT_REJECTED` as order states) and conflated
postpaid settlement with confirmation. The review requires a redesign where
**Order Status** and **Payment Status** are separate concepts:

- The **order machine** answers: *where is this order in fulfillment?*
- The **payment machine** answers: *where is this payment attempt?*
- An order in `PENDING_PAYMENT` may have 0..n payment records (each submitted,
  rejected, void); the *latest* payment record drives the customer-facing
  display status (§6), never the order state.
- **A payment rejection never moves the order to a "rejected" state** — the
  order remains `PENDING_PAYMENT`, fully alive, awaiting a new reference or
  cancellation. This is the direct resolution of review §4.1 ("a payment
  rejection must not accidentally destroy an otherwise valid order").

### 1.1 Old-name → new-concept mapping (resolves review §4.1)

| v0.1.0 name | v0.2.0 concept | Where it lives now |
| --- | --- | --- |
| `PAYMENT_SUBMITTED` (order state) | Payment record status `submitted` | payment machine only; order stays `pending_payment` |
| `PAYMENT_REJECTED` (order state) | Payment record status `rejected` | payment machine only; order stays `pending_payment` |
| `PAID_CONFIRMED` (order state) | Order state `confirmed` + payment `confirmed` | two records updated in one transaction |
| `SETTLED_POSTPAID` (payment marker) | Payment status `settled` (postpaid) | payment machine; order completes after settlement |
| `PACKING`, `READY_FOR_PICKUP`, `DISPATCHED`, `COMPLETED`, `CANCELLED` | unchanged order states | order machine |

## 2. Order status machine (authoritative)

Enum `order_status`:
`draft`, `pending_payment`, `awaiting_acceptance`, `confirmed`, `packing`,
`ready_for_pickup`, `dispatched`, `completed`, `cancelled`.

`draft` exists **only inside the checkout transaction** (snapshot assembly);
no order is ever persisted in `draft`. It appears in history rows only as
`from_status`.

### 2.1 Transition table

| # | From → To | Actor | Precondition | Side effects (atomic) | Audit event |
| --- | --- | --- | --- | --- | --- |
| O1 | (—) → `draft` → `pending_payment` | customer (checkout, prepaid channel) | cart non-empty; all items active; stock reservable | create order (+`order_code` D-1); snapshot items; **reserve stock** (reservation `active`, `expires_at = now + TTL`); cart → `converted`; emit `order.created` | `order.created` |
| O2 | (—) → `draft` → `awaiting_acceptance` | customer (checkout, postpaid, store setting `postpaid_require_acceptance = true`) | as O1 | as O1 + create payment record `open_postpaid`; emit `order.awaiting_acceptance` | `order.created` |
| O3 | (—) → `draft` → `confirmed` | customer + system (checkout, postpaid, `postpaid_require_acceptance = false`) | as O1 | as O2 + **lock reservation** (`expires_at = NULL`, status stays `active` w/o expiry — see §4); system confirm | `order.created`, `order.confirmed(system)` |
| O4 | `pending_payment` → `confirmed` | staff (`payments:confirm`) | latest payment record `submitted`; staff verified it against the store channel | payment → `confirmed`; **commit reservation** (on_hand −= qty, reserved −= qty); emit `order.status_changed`, `payment.confirmed` | `payment.confirmed`, `order.confirmed` |
| O5 | `awaiting_acceptance` → `confirmed` | staff (`orders:accept_postpaid`) | order `awaiting_acceptance` | **lock reservation** (no expiry); emit `order.status_changed` | `order.postpaid_accepted` |
| O6 | `confirmed` → `packing` | staff (`orders:fulfill`) | order `confirmed`; fulfillment mode known | create picking task + picking items; emit `picking.task_created` | `order.packing_started` |
| O7 | `packing` → `ready_for_pickup` | staff (`orders:fulfill`) | mode `pickup`; all picking items `picked` | emit `order.status_changed`; customer notification | `order.ready_for_pickup` |
| O8 | `packing` → `dispatched` | staff (`orders:fulfill`) | mode `delivery`; all picking items `picked` | emit `order.status_changed`; customer notification | `order.dispatched` |
| O9 | `ready_for_pickup` → `completed` | staff (`orders:fulfill`) | postpaid ⇒ settle payment first (§3 P4, same transaction) | postpaid: **commit reservation**; payment → `settled`; emit `order.status_changed` | `order.completed`, `payment.settled` |
| O10 | `dispatched` → `completed` | staff (`orders:fulfill`) | as O9 (goods confirmed handed over) | as O9 | `order.completed`, `payment.settled` |
| O11 | `pending_payment` → `cancelled` | customer (own) or staff (`orders:cancel`) | no payment record `submitted` (a pending reference must be voided by staff instead — §3 P5) | **release reservation**; payment records `submitted` → forbidden for customer, staff path voids first; emit `order.status_changed` | `order.cancelled` |
| O12 | `awaiting_acceptance` → `cancelled` | customer (own) or staff | — | **release reservation**; payment `open_postpaid` → `void` | `order.cancelled` |
| O13 | `confirmed` → `cancelled` | staff (`orders:cancel`) | before dispatch; prepaid already committed ⇒ **restock** (on_hand += committed qty) | restock or release; payment `confirmed` stays (refund handled off-platform, BR-13); emit `order.status_changed` | `order.cancelled` |
| O14 | `packing` → `cancelled` | staff (`orders:cancel`) | before dispatch | restock committed qty; cancel picking task | `order.cancelled` |
| O15 | `ready_for_pickup` → `cancelled` | staff (`orders:cancel`) | store policy (customer never collected) | restock; audit reason | `order.cancelled` |
| O16 | `pending_payment`/`awaiting_acceptance` → `cancelled` | **system** (reservation expiry sweep) | reservation `active` AND `expires_at < now()` | **expire reservation**; auto-cancel with reason `reservation_expired`; emit `order.status_changed`; customer notification | `order.cancelled(system)`, `reservation.expired` |

**Forbidden transitions** (validated by the service layer, tested exhaustively):
any transition not listed above, e.g. `pending_payment → packing`,
`completed → cancelled`, `dispatched → ready_for_pickup`,
`cancelled → *`. Violations return `409 ORDER_INVALID_TRANSITION` with
`details {from, to}`.

### 2.2 Cancellation rights summary

| Actor | May cancel from | Notes |
| --- | --- | --- |
| Customer | `pending_payment` (no submitted reference), `awaiting_acceptance` | self-service; reason optional |
| Staff (`orders:cancel`) | `pending_payment`, `awaiting_acceptance`, `confirmed`, `packing`, `ready_for_pickup` | reason mandatory; restocks committed units; must void a submitted payment first (P5) |
| Staff | `dispatched` | **not cancellable** — handled off-platform as a return (out of MVP scope) |
| System | `pending_payment`, `awaiting_acceptance` | reservation expiry only (O16) |

## 3. Payment status machine (authoritative)

Enum `payment_status`:
`open_postpaid`, `submitted`, `confirmed`, `rejected`, `settled`, `void`.

One order has 0..n payment records; **at most one** may be in an active state
(`open_postpaid` or `submitted`) — enforced by a partial unique index
(DATABASE_SCHEMA §3.9). Rejected/void records are immutable history.

| # | From → To | Actor | Precondition | Side effects | Audit event |
| --- | --- | --- | --- | --- | --- |
| P1 | (—) → `open_postpaid` | system (postpaid checkout O2/O3) | channel is `cash_on_delivery`/`cash_on_pickup` | created with `reference = NULL` (CHECK constraint) | `payment.opened_postpaid` |
| P2 | (—) → `submitted` | customer | order `pending_payment`; channel prepaid (`lipa_namba`/`bank_transfer`); reference non-empty; attempts < max (store setting, default 3); rate limit 3/order/hour | emit `payment.submitted` → staff queue | `payment.submitted` |
| P3 | `submitted` → `confirmed` | staff (`payments:confirm`) | staff checked the store's channel statement; amount matches order total | triggers O4 (same transaction) | `payment.confirmed` |
| P4 | `open_postpaid` → `settled` | staff (`payments:confirm`) | at handover (O9/O10); cash received / pickup paid | triggers order completion | `payment.settled` |
| P5 | `submitted` → `void` | staff (`orders:cancel` path) | order being cancelled with a reference still under review | order → `cancelled` (O11 staff variant); reservation released | `payment.voided` |
| P6 | `submitted` → `rejected` | staff (`payments:confirm`), reason mandatory | reference not found / amount mismatch | order **stays `pending_payment`**; `attempts += 1`; customer notified with reason; reservation untouched (TTL still governs, §4) | `payment.rejected` |

**Idempotency:** P3, P4, P6 are idempotent — a repeated call with the same
payment record in a terminal state returns the current state with `200` and
writes **no** second history row (status-guarded UPDATE; tested).

**Prepaid vs postpaid workflows (review §4.1 explicit requirement):**

- **Prepaid** (`lipa_namba`, `bank_transfer`): submission (P2) and
  confirmation (P3) are separate actions by different parties (customer vs
  staff). Fulfillment (`confirmed → packing`) **cannot begin** before P3 —
  order confirmation *is* the payment confirmation.
- **Postpaid** (`cash_on_delivery`, `cash_on_pickup`): fulfillment may begin
  only after acceptance — auto (O3, store setting off) or staff accept (O5,
  store setting on, **default on**). The payment record settles (P4) at the
  exact handover moment (O9/O10), in the same transaction as completion.
  No reference is ever submitted for postpaid orders (CHECK constraint).

## 4. Reservation lifecycle interplay (D-5 — approved in principle)

Reservation statuses (`stock_reservations.status`):
`active` → `committed` | `released` | `expired`; `active` may be **locked**
(expiry removed) when its order becomes `confirmed`.

| Event | Trigger | Effect on reservation | Effect on inventory |
| --- | --- | --- | --- |
| Reserve | O1/O2/O3 checkout | `active`, `expires_at = now + TTL` (store setting `reservation_ttl_minutes`, platform default 120 — **configurable, never hardcoded**; `store_settings` table) | `reserved += qty` (atomic conditional UPDATE, §5) |
| Lock | O3/O5 (postpaid accepted/confirmed) | `expires_at = NULL` (reservation no longer expirable) | — |
| Commit | O4 (prepaid confirmed) or O9/O10 (postpaid completed) | `committed` | `on_hand -= qty AND reserved -= qty` |
| Release | O11/O12 cancel before commit | `released` | `reserved -= qty` |
| Restock | O13/O14/O15 cancel after commit | stays `committed` (restock recorded as separate inventory adjustment row) | `on_hand += qty` (adjustment logged) |
| Expire | O16 sweep (runs ≥ every 60 s + at startup, `FOR UPDATE SKIP LOCKED`, idempotent) | `expired` | `reserved -= qty` |

- **Do not reserve stock indefinitely** (review): every active reservation has
  a non-null `expires_at` until locked; the sweep guarantees release even
  after service interruption (a reservation created but never confirmed by an
  interrupted transaction is rolled back by the DB transaction itself; an
  interrupted *sweep* is re-run at startup — recovery requirement R-RES-3).
- Rejection (P6) does **not** release the reservation — the customer may
  re-submit within the TTL; the TTL decides when the hold is "no longer
  valid" (review §4.1 wording implemented exactly).

## 5. Concurrency protection (review §4.6)

1. Reserve uses a single atomic statement:
   `UPDATE inventory SET reserved = reserved + :q WHERE product_id = :p AND on_hand - reserved >= :q`
   — rowcount 0 ⇒ `409 STOCK_INSUFFICIENT`. No read-then-write window.
2. `CHECK (reserved >= 0)`, `CHECK (on_hand >= 0)`,
   `CHECK (on_hand >= reserved)` as DB-level backstop.
3. Order creation and reservation are one transaction — no order can exist
  with missing reservations.
4. Idempotency-Key on checkout prevents duplicate orders from retried
   requests; `UNIQUE(order_id, product_id)` on reservations prevents double
   reservation from internal retries.
5. Acceptance test T-RES-01 (TESTING.md §3.9): 20 concurrent checkouts for
  the last 10 units ⇒ exactly 10 succeed, 10 get `STOCK_INSUFFICIENT`,
  `reserved = 10`, zero oversell.

## 6. Customer-facing display status (derived, read-only)

Shoppers see a display status derived from (order status, latest payment
status) — defined once here so PWA, notifications and support scripts agree:

| Order status | Latest payment | Display status (string, i18n-able) |
| --- | --- | --- |
| `pending_payment` | none | `AWAITING_PAYMENT_REFERENCE` |
| `pending_payment` | `submitted` | `PAYMENT_UNDER_REVIEW` |
| `pending_payment` | `rejected` | `PAYMENT_REJECTED_RESUBMIT` |
| `awaiting_acceptance` | `open_postpaid` | `AWAITING_STORE_ACCEPTANCE` |
| `confirmed` | `confirmed` | `PAYMENT_CONFIRMED` |
| `confirmed` | `open_postpaid` | `PREPARING (pay at handover)` |
| `packing` / `ready_for_pickup` / `dispatched` / `completed` / `cancelled` | — | the order status itself |

## 7. History, audit and who-did-what

- Every order transition appends `order_status_history` (from, to,
  `actor_type`, `actor_user_id`, note, ts) in the same transaction —
  one row per transition, never updated.
- Every payment transition appends to `audit_logs` with actor identity
  (FR-AUD); payment records keep `submitted_at/confirmed_at/rejected_at/
  rejected_reason/confirmed_by`.
- The three automated acceptance suites: T-ORD (machine matrix),
  T-PAY (payment flows incl. rejection-keeps-order-alive),
  T-RES (reservation lifecycle + concurrency) — TESTING.md §3.3, §3.4, §3.9.
