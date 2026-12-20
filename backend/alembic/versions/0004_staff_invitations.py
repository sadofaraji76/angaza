"""M1 Stage 1B — staff invitations.

Revision ID: 0004_staff_invitations
Revises: 0003
Create Date: 2026-12-20
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0004_staff_invitations"
down_revision = "0003"
branch_labels = None
depends_on = None


def _uuid() -> postgresql.UUID:
    return postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "staff_invitations",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "organization_id",
            _uuid(),
            sa.ForeignKey("organizations.id", name="fk_si_org"),
            nullable=False,
        ),
        sa.Column(
            "store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_si_store"),
            nullable=True,
        ),
        sa.Column(
            "role_id",
            _uuid(),
            sa.ForeignKey("roles.id", name="fk_si_role"),
            nullable=False,
        ),
        sa.Column("invitee_email", sa.Text(), nullable=False),
        sa.Column("token_hash", sa.LargeBinary(), nullable=False, unique=True),
        sa.Column(
            "invited_by",
            _uuid(),
            sa.ForeignKey("users.id", name="fk_si_invited_by"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "accepted_by",
            _uuid(),
            sa.ForeignKey("users.id", name="fk_si_accepted_by"),
            nullable=True,
        ),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_si_org", "staff_invitations", ["organization_id"])
    op.create_index("ix_si_store", "staff_invitations", ["store_id"])
    op.create_index("ix_si_email", "staff_invitations", ["invitee_email"])


def downgrade() -> None:
    op.drop_index("ix_si_email", table_name="staff_invitations")
    op.drop_index("ix_si_store", table_name="staff_invitations")
    op.drop_index("ix_si_org", table_name="staff_invitations")
    op.drop_table("staff_invitations")
