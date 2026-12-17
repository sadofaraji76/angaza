"""M1 migration 0001 — approved M1 tables (IMPLEMENTATION_PLAN item 4 + audit).

Schema authority: DATABASE_SCHEMA.md v0.2.0 §4.1–4.3 (+audit §4.12) and the
IDENTITY_DESIGN §5 verification-hook columns (binding D-6). Only M1 tables;
guest_session_tickets deferred to the phase that owns shopping_sessions (P4)
— identity/ticket separation is preserved, not merged.

Revision ID: 0001
Revises:
Create Date: 2026-12-17
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def _uuid() -> sa.sql.type_api.TypeEngine:
    return postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    # --- tenancy -----------------------------------------------------------
    op.create_table(
        "organizations",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False, unique=True),
        sa.Column("contact_email", sa.Text()),
        sa.Column("contact_phone", sa.Text()),
        sa.Column("country", sa.Text(), nullable=False, server_default="TZ"),
        sa.Column("default_currency", sa.String(3), nullable=False, server_default="TZS"),
        sa.Column("timezone", sa.Text(), nullable=False, server_default="Africa/Dar_es_Salaam"),
        sa.Column("default_locale", sa.Text(), nullable=False, server_default="sw"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "stores",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "organization_id",
            _uuid(),
            sa.ForeignKey("organizations.id", name="fk_stores_org"),
            nullable=False,
        ),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("slug", sa.Text(), nullable=False, unique=True),
        sa.Column("store_code", sa.String(8), nullable=False, unique=True),
        sa.Column("address", sa.Text()),
        sa.Column("gps_lat", sa.Float()),
        sa.Column("gps_lng", sa.Float()),
        sa.Column("phone", sa.Text()),
        sa.Column("whatsapp", sa.Text()),
        sa.Column("opening_hours", postgresql.JSONB()),
        sa.Column("welcome_text", sa.Text()),
        sa.Column("banner_url", sa.Text()),
        sa.Column("announcement", sa.Text()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_stores_org", "stores", ["organization_id"])

    op.create_table(
        "users",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("email", sa.Text()),
        sa.Column("phone", sa.Text()),
        sa.Column("full_name", sa.Text(), nullable=False),
        sa.Column("password_hash", sa.Text()),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("locale", sa.Text()),
        sa.Column("is_platform_admin", sa.Boolean(), nullable=False, server_default=sa.false()),
        # D-6 verification hooks (IDENTITY_DESIGN §5 / ADR-015; no-op in MVP)
        sa.Column("phone_verified_at", sa.DateTime(timezone=True)),
        sa.Column("email_verified_at", sa.DateTime(timezone=True)),
        sa.Column("deleted_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint(
            "email IS NOT NULL OR phone IS NOT NULL", name="ck_users_contact_present"
        ),
    )
    op.create_index(
        "uq_users_email_live",
        "users",
        ["email"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )
    op.create_index(
        "uq_users_phone_live",
        "users",
        ["phone"],
        unique=True,
        postgresql_where=sa.text("deleted_at IS NULL"),
    )

    # --- RBAC (DATABASE_SCHEMA §4.3) ----------------------------------------
    op.create_table(
        "roles",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("code", sa.Text(), nullable=False, unique=True),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("scope", sa.String(8), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "permissions",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("code", sa.Text(), nullable=False, unique=True),
        sa.Column("description", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "role_permissions",
        sa.Column(
            "role_id", _uuid(), sa.ForeignKey("roles.id", name="fk_rp_role"), primary_key=True
        ),
        sa.Column(
            "permission_id",
            _uuid(),
            sa.ForeignKey("permissions.id", name="fk_rp_perm"),
            primary_key=True,
        ),
    )

    # --- memberships (org_users / store_users; DATABASE_SCHEMA §4.1) --------
    op.create_table(
        "org_users",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "organization_id",
            _uuid(),
            sa.ForeignKey("organizations.id", name="fk_ou_org"),
            nullable=False,
        ),
        sa.Column("user_id", _uuid(), sa.ForeignKey("users.id", name="fk_ou_user"), nullable=False),
        sa.Column(
            "role_id",
            _uuid(),
            sa.ForeignKey("roles.id", name="fk_ou_role"),
            nullable=False,
        ),
        sa.Column("assigned_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("organization_id", "user_id", "role_id", name="uq_org_users_live"),
    )
    op.create_index("ix_org_users_org", "org_users", ["organization_id"])
    op.create_index("ix_org_users_user", "org_users", ["user_id"])

    op.create_table(
        "store_users",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("store_id", _uuid(), sa.ForeignKey("stores.id", name="fk_su_store"), nullable=False),
        sa.Column("user_id", _uuid(), sa.ForeignKey("users.id", name="fk_su_user"), nullable=False),
        sa.Column("role_id", _uuid(), sa.ForeignKey("roles.id", name="fk_su_role"), nullable=False),
        sa.Column("assigned_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("store_id", "user_id", "role_id", name="uq_store_users_live"),
    )
    op.create_index("ix_store_users_store", "store_users", ["store_id"])
    op.create_index("ix_store_users_user", "store_users", ["user_id"])

    # --- store settings (platform-default seed rows at store creation) -----
    op.create_table(
        "store_settings",
        sa.Column(
            "store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_ss_store"),
            primary_key=True,
        ),
        sa.Column(
            "reservation_ttl_minutes",
            sa.Integer(),
            nullable=False,
            server_default="120",
        ),
        sa.Column(
            "postpaid_require_acceptance",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column(
            "payment_resubmit_max_attempts",
            sa.Integer(),
            nullable=False,
            server_default="3",
        ),
        sa.Column("queue_max_waiting", sa.Integer(), nullable=False, server_default="25"),
        sa.Column("queue_no_show_expiry_minutes", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("guest_token_ttl_minutes", sa.Integer(), nullable=False, server_default="240"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("reservation_ttl_minutes > 0", name="ck_ss_reserv_ttl"),
        sa.CheckConstraint(
            "payment_resubmit_max_attempts > 0", name="ck_ss_resubmit_max"
        ),
    )

    # --- token persistence (§4.2) -------------------------------------------
    op.create_table(
        "refresh_tokens",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("user_id", _uuid(), sa.ForeignKey("users.id", name="fk_rt_user"), nullable=False),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False, unique=True),
        sa.Column("parent_id", _uuid(), sa.ForeignKey("refresh_tokens.id", name="fk_rt_parent")),
        sa.Column("status", sa.String(8), nullable=False, server_default="active"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("rotated_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_reason", sa.Text()),
        sa.Column("replaced_by_id", _uuid(), sa.ForeignKey("refresh_tokens.id", name="fk_rt_replaced")),
        sa.Column("ip", sa.Text()),
        sa.Column("user_agent", sa.Text()),
    )
    op.create_index("ix_refresh_tokens_user_status", "refresh_tokens", ["user_id", "status"])
    op.create_index(
        "ix_refresh_tokens_sweep",
        "refresh_tokens",
        ["expires_at"],
        postgresql_where=sa.text("status = 'active'"),
    )

    op.create_table(
        "guest_identities",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("store_id", _uuid(), sa.ForeignKey("stores.id", name="fk_gi_store"), nullable=False),
        sa.Column("user_id", _uuid(), sa.ForeignKey("users.id", name="fk_gi_user")),
        sa.Column("display_label", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("last_seen_at", sa.DateTime(timezone=True)),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_reason", sa.Text()),
    )
    op.create_index("ix_guest_identities_sweep", "guest_identities", ["store_id", "expires_at"])
    op.create_index(
        "uq_guest_identities_store_user",
        "guest_identities",
        ["store_id", "user_id"],
        unique=True,
        postgresql_where=sa.text("user_id IS NOT NULL AND revoked_at IS NULL"),
    )
    op.create_index("ix_guest_identities_store", "guest_identities", ["store_id"])

    # --- audit (§4.12 — append-only; M1 isolation probes write here) --------
    op.create_table(
        "audit_logs",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("organization_id", _uuid(), sa.ForeignKey("organizations.id", name="fk_al_org")),
        sa.Column("store_id", _uuid(), sa.ForeignKey("stores.id", name="fk_al_store")),
        sa.Column("actor_user_id", _uuid(), sa.ForeignKey("users.id", name="fk_al_user")),
        sa.Column("actor_type", sa.Text(), nullable=False),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column("target_type", sa.Text()),
        sa.Column("target_id", _uuid()),
        sa.Column("before", postgresql.JSONB()),
        sa.Column("after", postgresql.JSONB()),
        sa.Column("request_id", sa.Text()),
        sa.Column("ip", sa.Text()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_audit_logs_org_created", "audit_logs", ["organization_id", "created_at"])
    op.create_index("ix_audit_logs_actor_created", "audit_logs", ["actor_user_id", "created_at"])
    op.create_index("ix_audit_logs_action_created", "audit_logs", ["action", "created_at"])
    op.create_index("ix_audit_logs_target", "audit_logs", ["target_type", "target_id"])


def downgrade() -> None:
    op.drop_table("audit_logs")
    op.drop_index("ix_guest_identities_store", table_name="guest_identities")
    op.drop_index("uq_guest_identities_store_user", table_name="guest_identities")
    op.drop_index("ix_guest_identities_sweep", table_name="guest_identities")
    op.drop_table("guest_identities")
    op.drop_index("ix_refresh_tokens_sweep", table_name="refresh_tokens")
    op.drop_index("ix_refresh_tokens_user_status", table_name="refresh_tokens")
    op.drop_table("refresh_tokens")
    op.drop_table("store_settings")
    op.drop_index("ix_store_users_user", table_name="store_users")
    op.drop_index("ix_store_users_store", table_name="store_users")
    op.drop_table("store_users")
    op.drop_index("ix_org_users_user", table_name="org_users")
    op.drop_index("ix_org_users_org", table_name="org_users")
    op.drop_table("org_users")
    op.drop_table("role_permissions")
    op.drop_table("permissions")
    op.drop_table("roles")
    op.drop_index("uq_users_phone_live", table_name="users")
    op.drop_index("uq_users_email_live", table_name="users")
    op.drop_table("users")
    op.drop_index("ix_stores_org", table_name="stores")
    op.drop_table("stores")
    op.drop_table("organizations")
