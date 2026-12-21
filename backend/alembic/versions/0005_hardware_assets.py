"""Stage 2 preview — hardware assets registry (partnership strategy).

Revision ID: 0005_hardware_assets
Revises: 0004_staff_invitations
Create Date: 2026-12-21
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0005_hardware_assets"
down_revision = "0004_staff_invitations"
branch_labels = None
depends_on = None


def _uuid() -> postgresql.UUID:
    return postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "hardware_assets",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column("serial_number", sa.Text(), nullable=False, unique=True),
        sa.Column("model", sa.Text(), nullable=False),
        sa.Column("manufacturer", sa.Text(), nullable=False),
        sa.Column(
            "store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_hw_asset_store"),
            nullable=True,
        ),
        sa.Column(
            "camera_id",
            _uuid(),
            sa.ForeignKey(
                "cameras.id", name="fk_hw_asset_camera", ondelete="SET NULL"
            ),
            nullable=True,
        ),
        sa.Column("purchased_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cost_cents", sa.Integer(), nullable=True),
        sa.Column("currency", sa.String(3), nullable=False, server_default="TZS"),
        sa.Column("warranty_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="in_stock"),
        sa.Column(
            "financed_to_store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_hw_asset_fin_store"),
            nullable=True,
        ),
        sa.Column("financed_amount_cents", sa.Integer(), nullable=True),
        sa.Column("financed_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("financing_terms", postgresql.JSONB(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "status IN ('in_stock','in_transit','deployed','returned','retired')",
            name="ck_hw_asset_status",
        ),
    )
    op.create_index("ix_hw_assets_store", "hardware_assets", ["store_id"])
    op.create_index("ix_hw_assets_status", "hardware_assets", ["status"])


def downgrade() -> None:
    op.drop_index("ix_hw_assets_status", table_name="hardware_assets")
    op.drop_index("ix_hw_assets_store", table_name="hardware_assets")
    op.drop_table("hardware_assets")
