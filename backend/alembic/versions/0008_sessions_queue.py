"""Stage 4A — live shopping sessions + queue.

Revision ID: 0008_sessions_queue
Revises: 0007_catalog_inventory
Create Date: 2026-12-21
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0008_sessions_queue"
down_revision = "0007_catalog_inventory"
branch_labels = None
depends_on = None


def _uuid() -> postgresql.UUID:
    return postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "shopping_sessions",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_ss_store"),
            nullable=False,
        ),
        sa.Column("kind", sa.String(20), nullable=False, server_default="one_to_one"),
        sa.Column(
            "status", sa.String(20), nullable=False, server_default="scheduled"
        ),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column(
            "camera_id",
            _uuid(),
            sa.ForeignKey("cameras.id", name="fk_ss_camera"),
            nullable=True,
        ),
        sa.Column(
            "operator_user_id",
            _uuid(),
            sa.ForeignKey("users.id", name="fk_ss_operator"),
            nullable=True,
        ),
        sa.Column("scheduled_start_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("ended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
        sa.CheckConstraint("kind IN ('public','one_to_one')", name="ck_ss_kind"),
        sa.CheckConstraint(
            "status IN ('scheduled','live','ended','cancelled')",
            name="ck_ss_status",
        ),
    )
    op.create_index("ix_ss_store", "shopping_sessions", ["store_id"])
    op.create_index("ix_ss_status", "shopping_sessions", ["status"])

    op.create_table(
        "session_queue",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "session_id",
            _uuid(),
            sa.ForeignKey("shopping_sessions.id", name="fk_sq_session"),
            nullable=False,
        ),
        sa.Column(
            "guest_identity_id",
            _uuid(),
            sa.ForeignKey("guest_identities.id", name="fk_sq_guest"),
            nullable=False,
        ),
        sa.Column("status", sa.String(20), nullable=False, server_default="waiting"),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column(
            "joined_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
        sa.Column("invited_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()
        ),
        sa.CheckConstraint(
            "status IN ('waiting','invited','active','done','no_show','left')",
            name="ck_sq_status",
        ),
        sa.UniqueConstraint(
            "session_id", "guest_identity_id", name="uq_sq_session_guest"
        ),
    )
    op.create_index(
        "ix_sq_session_status_pos", "session_queue", ["session_id", "status", "position"]
    )


def downgrade() -> None:
    op.drop_index("ix_sq_session_status_pos", table_name="session_queue")
    op.drop_table("session_queue")
    op.drop_index("ix_ss_status", table_name="shopping_sessions")
    op.drop_index("ix_ss_store", table_name="shopping_sessions")
    op.drop_table("shopping_sessions")
