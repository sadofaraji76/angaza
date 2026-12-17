"""Typed identifiers + UUIDv7 helpers (app-side generated, time-ordered).

Docs: DATABASE_SCHEMA.md conventions — "UUID v7 primary keys (app-side
generated, time-ordered)".

Security note (corrected per M1 review): UUIDv7 ids are NON-SECRET,
time-ordered identifiers. They embed a creation timestamp and must NOT be
treated as an authorization control, an anti-enumeration guarantee, or a
substitute for access checks. Access control depends on authentication
(bearer/cookie verification), authorization (RBAC permission checks) and
tenant scoping (TenantContext + repository filters, BR-01/ADR-002). UUIDv7
is chosen for index locality and operational benefits only; any resource
accessed by id passes through the tenant-scoped repository regardless.
"""

from __future__ import annotations

import os
import time
import uuid
from typing import TypeVar

# Domain-id newtypes keep call sites honest (org_id is not a store_id).
type OrganizationId = uuid.UUID
type StoreId = uuid.UUID
type UserId = uuid.UUID
type RoleId = uuid.UUID
type GuestIdentityId = uuid.UUID
type RefreshTokenId = uuid.UUID
type AuditLogId = uuid.UUID
T = TypeVar("T")

# Bare aliases for untyped flows (kept minimal on purpose).
type ID = uuid.UUID


def uuid7() -> uuid.UUID:
    """RFC 9562 UUIDv7: unix-ms timestamp + random, time-ordered (Postgres 18
    has uuidv7(); we generate app-side for 16 compatibility)."""
    unix_ms = time.time_ns() // 1_000_000
    rand_a = int.from_bytes(os.urandom(4), "big") & 0xFFF  # 12 bits
    rand_b = int.from_bytes(os.urandom(8), "big") & ((1 << 62) - 1)
    uuid_int = (unix_ms & 0xFFFFFFFFFFFF) << 80
    uuid_int |= 0x7 << 76  # version 7
    uuid_int |= 0b10 << 62  # RFC 4122 variant
    uuid_int |= rand_a << 64  # 12-bit rand
    uuid_int |= rand_b  # 62-bit rand (variant bits already set)
    return uuid.UUID(int=uuid_int)


def new_uuid7() -> uuid.UUID:
    """Alias used by ORM defaults."""
    return uuid7()
