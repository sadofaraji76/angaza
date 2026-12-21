"""Permission catalog + role seed — SINGLE SOURCE parity with PERMISSIONS.md.

PERMISSIONS.md v0.2.0 §2 is authoritative; T-RBAC-05 (parity CI) compares
this catalog to the doc and fails on any drift. Guests hold exactly the
customer set (D-6) — nothing more.
"""

from __future__ import annotations

from typing import Final

# --- permission codes (PERMISSIONS.md §2 distinctive permissions + §3) ------
# Full catalog; endpoints referencing a code exist in later phases.

PERMISSION_CATALOG: Final[tuple[str, ...]] = (
    # platform
    "orgs:manage",
    "plans:manage",
    "platform:audit",
    "platform:analytics",
    # org scope
    "stores:manage",
    "hardware:manage",
    "users:manage",
    "org:audit:read",
    "org:analytics:read",
    "org:settings:manage",
    # store scope — catalog/inventory
    "catalog:manage",
    "catalog:read",
    "inventory:manage",
    # store scope — cameras/sessions/queue
    "cameras:manage",
    "cameras:control",
    "presets:manage",
    "sessions:schedule",
    "sessions:manage",
    "queue:manage",
    "sessions:pin",
    # store scope — orders/payments/fulfillment
    "orders:read",
    "orders:fulfill",
    "orders:cancel",
    "orders:accept_postpaid",
    "payments:configure",
    "payments:confirm",
    "picking:claim",
    "picking:tick",
    # store scope — admin
    "settings:manage",
    "audit:read",
    "analytics:read",
    # customer/guest (store-scoped shoppers; D-6: guests identical)
    "shop:browse",
    "cart:manage-own",
    "orders:create-own",
    "orders:read-own",
    "orders:cancel-own",
    "payments:submit-own",
    "queue:join",
)

# --- roles (code, name, scope, permissions) — PERMISSIONS.md §2 ------------

PLATFORM_ADMIN: Final = "platform_admin"
ORG_MANAGER: Final = "org_manager"
STORE_ADMIN: Final = "store_admin"
OPERATOR: Final = "operator"
PICKER: Final = "picker"
CUSTOMER: Final = "customer"
GUEST: Final = "guest"

_READ_ONLY_STORE: Final = ("orders:read", "catalog:read", "analytics:read")

ROLE_SEED: Final[tuple[tuple[str, str, str, tuple[str, ...]], ...]] = (
    (
        PLATFORM_ADMIN,
        "Platform administrator",
        "platform",
        PERMISSION_CATALOG,  # all below + platform-only four
    ),
    (
        ORG_MANAGER,
        "Organization manager",
        "org",
        (
            "stores:manage",
            "hardware:manage",
            "users:manage",
            "org:audit:read",
            "org:analytics:read",
            "org:settings:manage",
            *_READ_ONLY_STORE,
        ),
    ),
    (
        STORE_ADMIN,
        "Store administrator",
        "store",
        (
"catalog:read",
            "catalog:manage",
            "inventory:manage",
            "cameras:manage",
            "presets:manage",
            "sessions:schedule",
            "sessions:manage",
            "queue:manage",
            "sessions:pin",
            "orders:read",
            "payments:configure",
            "payments:confirm",
            "orders:fulfill",
            "orders:cancel",
            "orders:accept_postpaid",
            "users:manage",
            "settings:manage",
            "audit:read",
            "analytics:read",
        ),
    ),
    (
        OPERATOR,
        "Live-session operator",
        "store",
        ("sessions:manage", "queue:manage", "sessions:pin", "cameras:control", "orders:read"),
    ),
    (
        PICKER,
        "Order picker",
        "store",
        ("picking:claim", "picking:tick", "orders:read", "orders:fulfill"),
    ),
    (
        CUSTOMER,
        "Registered customer",
        "store",
        (
            "shop:browse",
            "cart:manage-own",
            "orders:create-own",
            "orders:read-own",
            "orders:cancel-own",
            "payments:submit-own",
            "queue:join",
        ),
    ),
    (
        GUEST,
        "Guest shopper (pseudonymous)",
        "store",
        (  # identical to customer (D-6: guests are first-class shoppers)
            "shop:browse",
            "cart:manage-own",
            "orders:create-own",
            "orders:read-own",
            "orders:cancel-own",
            "payments:submit-own",
            "queue:join",
        ),
    ),
)


def permissions_for_role(role_code: str) -> frozenset[str]:
    """Static lookup used by the seed and the parity test."""
    for code, _name, _scope, perms in ROLE_SEED:
        if code == role_code:
            return frozenset(perms)
    raise KeyError(f"unknown role: {role_code}")


ALL_PERMISSIONS: Final[frozenset[str]] = frozenset(PERMISSION_CATALOG)
