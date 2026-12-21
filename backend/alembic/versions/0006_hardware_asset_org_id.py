"""Stage 2 preview — organization_id on hardware_assets (scoping fix).

Revision ID: 0006_hardware_asset_org_id
Revises: 0005_hardware_assets
Create Date: 2026-12-21
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0006_hardware_asset_org_id"
down_revision = "0005_hardware_assets"
branch_labels = None
depends_on = None


def _uuid() -> postgresql.UUID:
    return postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.add_column(
        "hardware_assets",
        sa.Column(
            "organization_id",
            _uuid(),
            sa.ForeignKey("organizations.id", name="fk_hw_asset_org"),
            nullable=True,
        ),
    )
    op.create_index("ix_hw_assets_org", "hardware_assets", ["organization_id"])


def downgrade() -> None:
    op.drop_index("ix_hw_assets_org", table_name="hardware_assets")
    op.drop_column("hardware_assets", "organization_id")
