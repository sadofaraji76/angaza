"""Stage 2 — catalog, inventory, stock reservations.

Revision ID: 0007_catalog_inventory
Revises: 0006_hardware_asset_org_id
Create Date: 2026-12-21
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0007_catalog_inventory"
down_revision = "0006_hardware_asset_org_id"
branch_labels = None
depends_on = None


def _uuid() -> postgresql.UUID:
    return postgresql.UUID(as_uuid=True)


def upgrade() -> None:
    op.create_table(
        "categories",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_cat_store"),
            nullable=False,
        ),
        sa.Column(
            "parent_id",
            _uuid(),
            sa.ForeignKey("categories.id", name="fk_cat_parent"),
            nullable=True,
        ),
        sa.Column("name_sw", sa.Text(), nullable=False),
        sa.Column("name_en", sa.Text(), nullable=False),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_categories_store", "categories", ["store_id"])
    op.create_index("ix_categories_parent", "categories", ["parent_id"])

    op.create_table(
        "products",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_prod_store"),
            nullable=False,
        ),
        sa.Column(
            "category_id",
            _uuid(),
            sa.ForeignKey("categories.id", name="fk_prod_category"),
            nullable=True,
        ),
        sa.Column("sku", sa.Text(), nullable=False),
        sa.Column("name_sw", sa.Text(), nullable=False),
        sa.Column("name_en", sa.Text(), nullable=False),
        sa.Column("description_sw", sa.Text(), nullable=True),
        sa.Column("description_en", sa.Text(), nullable=True),
        sa.Column("price_cents", sa.Integer(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="TZS"),
        sa.Column("image_url", sa.Text(), nullable=True),
        sa.Column("is_live_pinnable", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("store_id", "sku", name="uq_products_store_sku"),
        sa.CheckConstraint("price_cents >= 0", name="ck_products_price_nonneg"),
    )
    op.create_index("ix_products_store", "products", ["store_id"])
    op.create_index("ix_products_category", "products", ["category_id"])

    op.create_table(
        "inventory",
        sa.Column(
            "product_id",
            _uuid(),
            sa.ForeignKey("products.id", name="fk_inv_product"),
            primary_key=True,
        ),
        sa.Column("quantity_on_hand", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("quantity_reserved", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("low_stock_threshold", sa.Integer(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("quantity_on_hand >= 0", name="ck_inv_onhand_nonneg"),
        sa.CheckConstraint("quantity_reserved >= 0", name="ck_inv_reserved_nonneg"),
        sa.CheckConstraint(
            "quantity_reserved <= quantity_on_hand",
            name="ck_inv_reserved_le_onhand",
        ),
    )

    op.create_table(
        "inventory_adjustments",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "product_id",
            _uuid(),
            sa.ForeignKey("products.id", name="fk_invadj_product"),
            nullable=False,
        ),
        sa.Column(
            "store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_invadj_store"),
            nullable=False,
        ),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("quantity_after", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column(
            "actor_user_id",
            _uuid(),
            sa.ForeignKey("users.id", name="fk_invadj_actor"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_invadj_product", "inventory_adjustments", ["product_id"])
    op.create_index("ix_invadj_store", "inventory_adjustments", ["store_id"])

    op.create_table(
        "stock_reservations",
        sa.Column("id", _uuid(), primary_key=True),
        sa.Column(
            "product_id",
            _uuid(),
            sa.ForeignKey("products.id", name="fk_res_product"),
            nullable=False,
        ),
        sa.Column(
            "store_id",
            _uuid(),
            sa.ForeignKey("stores.id", name="fk_res_store"),
            nullable=False,
        ),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False, server_default="reserved"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.CheckConstraint("quantity > 0", name="ck_res_qty_pos"),
        sa.CheckConstraint(
            "status IN ('reserved','locked','committed','released','expired')",
            name="ck_res_status",
        ),
    )
    op.create_index("ix_res_product", "stock_reservations", ["product_id"])
    op.create_index("ix_res_status_expires", "stock_reservations", ["status", "expires_at"])


def downgrade() -> None:
    op.drop_index("ix_res_status_expires", table_name="stock_reservations")
    op.drop_index("ix_res_product", table_name="stock_reservations")
    op.drop_table("stock_reservations")
    op.drop_index("ix_invadj_store", table_name="inventory_adjustments")
    op.drop_index("ix_invadj_product", table_name="inventory_adjustments")
    op.drop_table("inventory_adjustments")
    op.drop_table("inventory")
    op.drop_index("ix_products_category", table_name="products")
    op.drop_index("ix_products_store", table_name="products")
    op.drop_table("products")
    op.drop_index("ix_categories_parent", table_name="categories")
    op.drop_index("ix_categories_store", table_name="categories")
    op.drop_table("categories")
