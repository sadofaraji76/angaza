# IDENTITY_DESIGN.md — ANGAZA Customer Identity & Guest-Access Design

Version 0.2.0 · 2026-12-17 · Status: **Revised per technical review §4.2, §4.5, D-6**

## 1. The contradiction being resolved (review §4.2)

The v0.1.0 package said, in different places: guest tokens are
"store-scoped" (API spec §3.1, minted per store), "session-scoped"
(TESTING §3.1 "replay across stores fails" vs REQUIREMENTS FR-IDN-03
"bound to one store"), and also tied customer identity to session join
(WS auth required "participant of the session"). A customer who browses a
store, joins a public session, leaves it, keeps shopping, and later tracks an
order must not be re-minted or blocked — but v0.1.0's shapes made the
session the anchor.

**Resolution (binding design):**

- **Identity** = store-scoped `guest_identities` row (long-lived, rolling
  expiry, revocable). One per customer per store, transferable to a user
  account via one-way upgrade.
- **Authorization** = two token types over that identity:
  1. **Guest identity token** (store-scoped, TTL from
     `store_settings.guest_token_ttl_minutes`, default 240 min, rolling
     refresh on activity) — good for browsing, cart, checkout, order
     tracking, queue requests across **many sessions**.
  2. **Session ticket** (`guest_session_tickets`, short TTL ~10 min,
     one live session, revocable) — required only for the *sensitive*
     in-session actions: joining a live session's media stream, receiving
     session-scoped WS events, being pinned to, being invited 1:1.
- **No OTP anywhere in the MVP** (D-6 approved); abuse protections are
  rate limiting, TTLs, revocation, restricted permissions (§5) and audit.

## 2. Guest identity lifecycle

```
storefront entry ──mint──▶ guest_identities row (store-scoped)
   │                          │ rolling expiry (guest_token_ttl_minutes)
   │ browse / cart / checkout │ join session ──issue──▶ session ticket (per session)
   │ track orders             │                    revocable, short TTL
   ▼                          ▼
[optional] account upgrade: users row linked (one-way), guest row keeps
           user_id; future logins are password/phone based (no OTP in MVP)
```

| Property | Design |
| --- | --- |
| Scope | Exactly one store. Entering another store mints a **separate** identity; nothing carries across stores (no cross-store tracking — also a PDPA minimization point). |
| Token form | Opaque signed JWT with claims `aud=customer`, `gid` (guest identity id), `store`, `exp`. Presented as `Authorization: Bearer` over HTTPS. |
| Expiry | Rolling: refreshed on use up to `guest_token_ttl_minutes` since last activity; hard cap 24 h; identity row `expires_at` swept like sessions. |
| Revocation | Store suspension revokes all its guest identities (`revoked_reason=store_suspension`); abuse revocation by platform (`abuse`); both audit-logged. |
| Identity vs token | The **row** is the identity; the **token** is a revocable proof-of-holding. Re-minting a token for an existing identity is possible only via the original token (see §4 cookie-binding note). |
| Upgrade | `POST /auth/register-customer` with a contact identifier (email or phone, unverified by default — D-6). One-way link, orders/carts follow the identity. |

**Guest identity is not a person** — it is a pseudonymous store-scoped
handle. Staff UIs see "Guest (pseudonymous)" plus any contact details the
guest chose to provide; `customer_phone_verified=false` is always displayed
as *unverified* and never used for any access decision (D-6).

## 3. Token inventory (all surfaces)

| Token | Audience | Lifetime | Storage on client | Notes |
| --- | --- | --- | --- | --- |
| Staff access token | staff (`staff` aud) | 15 min | memory only (never localStorage) | refresh flow below |
| Staff refresh token | staff | 14 days sliding, rotated on use | `HttpOnly; Secure; SameSite=Strict` cookie, path `/api/v1/auth` | server-side `refresh_tokens` row, chain revocation |
| Guest identity token | `customer` aud, one store | `guest_token_ttl_minutes` (rolling, default 240 min) | memory + (optional) `HttpOnly` cookie for tab-restore | mints session tickets |
| Session ticket | `customer` aud, one session | ~10 min (config), single active per (session, guest) | memory only | required for WS session channels + media |
| Media token | provider-scoped | per media session, revoked at session end | memory only | issued via SFU adapter, never contains camera credentials |

## 4. Refresh-token rotation, reuse detection, cookies, CSRF (review §4.5)

- **Rotation:** every refresh issues a new opaque token; the old row moves to
  `rotated` with `replaced_by_id`. Only the newest token in a chain is valid.
- **Reuse detection:** presenting a `rotated`/`revoked` token ⇒ the entire
  chain is revoked, the attempt is audit-logged
  (`auth.refresh_reuse_detected`) and 401 is returned. This converts token
  theft into a detectable, fail-closed event.
- **Cookie settings:** `HttpOnly; Secure; SameSite=Strict`,
  `Path=/api/v1/auth` (auth endpoints only), no `Domain` attribute
  (host-only). Access tokens stay in memory and are sent as headers, so no
  CSRF surface for API calls; the cookie is posted only to
  `/auth/refresh|logout`.
- **CSRF:** the refresh/logout cookie is `SameSite=Strict`, which blocks
  cross-site sends in all evergreen browsers; additionally `/auth/refresh`
  requires a custom header (`X-Requested-With: angaza`) that simple
  cross-site forms cannot set (defense in depth for old browsers). No
  state-changing endpoint accepts cookie auth alone.
- **Logout:** revokes the presented chain + all guest session tickets of
  that identity; WS connections are terminated server-side (§6).
- **Suspension:** user/store/org suspension sweeps revoke refresh chains and
  guest identities immediately (not waiting for TTL) — `suspension` reason.

## 5. Abuse protections without OTP (D-6 mandatory list)

| Protection | Implementation |
| --- | --- |
| Rate limiting | Redis sliding window per BR-15: guest token mint 10/min/IP; assist requests 5/min/guest; checkout 10/min/guest; submit-payment 3/order/hour |
| Guest-token expiry & revocation | rolling TTL, hard cap, store-suspension sweep, abuse revocation with audit |
| Store-scoped identity | all guest data scoped by construction (§2); cross-store replay 404 + audit (BR-01) |
| Secure order access | orders readable only by owning `guest_identity_id`/`user_id` via store-scoped token; guessing another order's UUID ⇒ 404 + audit probe record |
| Restricted permissions | guests hold exactly: `shop:browse`, `cart:manage-own`, `orders:create-own`, `orders:read-own`, `payments:submit-own`, `queue:join` — nothing else (PERMISSIONS.md) |
| Unverified contact clarity | `customer_phone_verified=false` flag; staff UI badge "unverified"; no access decisions on it (D-6) |
| Future verification hooks | `users.phone_verified_at`, `email_verified_at` columns + `identity` module interface `verify_contact()` reserved (no-op in MVP) — documented seam, no SMS dependency |

## 6. WebSocket authentication & authorization (review §4.5)

**No tokens in query strings** (URLs get logged by proxies/CDNs). Design:

1. Client opens `GET /ws/…` **unauthenticated** (standard browser WS,
   `SameSite=Strict` cookies ride along automatically).
2. Server accepts the socket but marks it `pending`; a 10 s timer starts.
3. Client sends the first frame:
   `{"type": "auth", "token": "<access|guest|session-ticket>"}`.
4. Server validates (signature, `aud`, tenant scope, ticket status when the
   channel is session-scoped), replies
   `{"type": "auth.ok", "resume_from": <seq>|null}` or closes with a
   reason code (`401`, `403 scope`, `4401 ticket expired`).
5. All subsequent subscriptions are **server-derived from the token's
   tenant claims** — the client never names an org/store it wants events
   for; `subscribe` frames name only resource ids, and the server checks
   ownership (session participant, store staff role) before attaching.
6. **Connection revocation:** logout/suspension/ticket-revocation pushes an
   `auth.revoked` frame then closes the socket; a global connection registry
   keyed by `token_jti`/identity allows immediate termination across all
   replicas (Redis pub/sub `ctl:<identity>` channel).
7. **Replay protection:** `resume_from=<seq>` replays only within the same
   identity + session; a ticket cannot resume another guest's stream
   (ownership check on the replay buffer key).
8. **Rate limits:** WS connect 30/min/token (BR-15); frames after auth ≤
   20/s per connection (slow consumer gets `4408 slow` close).

Browser compatibility: standard WebSocket + cookie inheritance works on all
evergreen browsers and Android WebView; the first-frame auth avoids
`Sec-WebSocket-Protocol` hacks and query-string leakage. Non-browser clients
send the same first frame — one code path.

## 7. Account upgrade path (optional, no OTP)

`POST /auth/register-customer` (guest token) with
`{email? , phone?, display_name?}` creates a `users` row
(`password_hash` NULL until the customer sets a password) and links
`guest_identities.user_id`. Future visits may log in with email/phone +
password (`aud=customer`, same store scope). Contact fields remain
**unverified** until a future verification hook ships (Phase 8+ decision);
login never relies on unverified contact alone.

## 8. What changed vs v0.1.0 (summary)

| v0.1.0 | v0.2.0 | Review driver |
| --- | --- | --- |
| Guest token "bound to one store and one active session" (ambiguous) | Store-scoped identity + per-session tickets; cart/order flows never require a session | §4.2 |
| "Guest tokens … bound to one session" in TESTING | removed; session binding applies only to session tickets/media | §4.2 |
| WS auth via `?token=` query param | first-frame auth, no tokens in URLs | §4.5 |
| No refresh-token persistence design | `refresh_tokens` chain with rotation + reuse detection (DATABASE_SCHEMA §4.2) | §4.3 |
| FR-IDN-04 "attach account, no OTP" (buried) | Full abuse-protection table + unverified-contact flag + verification hooks (D-6) | D-6 |
| Suspension semantics vague | Immediate revocation sweeps (chains, guest identities, WS sockets) | §4.5 |
