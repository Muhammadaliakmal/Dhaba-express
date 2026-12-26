"""Create initial tables

Revision ID: 8950ec194a26
Revises:
Create Date: 2026-12-26 15:13:56.870333

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '8950ec194a26'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema - create all initial tables."""

    # users table
    op.create_table(
        "users",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=100), nullable=False),
        sa.Column("password_hash", sa.String(length=128), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.CheckConstraint("role IN ('customer', 'admin', 'kitchen_staff')", name="check_valid_role"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("username", name="uq_users_username"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_username", "users", ["username"], unique=False)
    op.create_index("ix_users_email", "users", ["email"], unique=False)
    op.create_index("ix_users_role_active", "users", ["role", "is_active"], unique=False)

    # categories table
    op.create_table(
        "categories",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_categories_name"),
    )
    op.create_index("ix_categories_name", "categories", ["name"], unique=False)

    # foods table
    op.create_table(
        "foods",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("category_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=True),
        sa.Column("price", sa.Integer(), nullable=False),
        sa.Column("cook_seconds", sa.Float(), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_soft_deleted", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("price > 0", name="check_positive_price"),
        sa.ForeignKeyConstraint(["category_id"], ["categories.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_foods_category_id", "foods", ["category_id"], unique=False)
    op.create_index("ix_foods_is_available", "foods", ["is_available"], unique=False)
    op.create_index("ix_foods_name", "foods", ["name"], unique=False)

    # customizations table
    op.create_table(
        "customizations",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("food_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("price_delta", sa.Integer(), nullable=False),
        sa.Column("is_required", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["food_id"], ["foods.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_customizations_food_id", "customizations", ["food_id"], unique=False)

    # ingredients table
    op.create_table(
        "ingredients",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("unit", sa.String(length=20), nullable=False),
        sa.Column("current_stock", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("minimum_stock", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_ingredients_name", "ingredients", ["name"], unique=False)
    op.create_index("ix_ingredients_current_stock", "ingredients", ["current_stock"], unique=False)
    op.create_index("ix_ingredients_minimum_stock", "ingredients", ["minimum_stock"], unique=False)

    # recipes table
    op.create_table(
        "recipes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("food_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("ingredient_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("base_quantity", sa.Integer(), nullable=False),
        sa.Column("adjust_per_portion", sa.Integer(), nullable=False),
        sa.Column("adjust_per_customization", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["food_id"], ["foods.id"], ),
        sa.ForeignKeyConstraint(["ingredient_id"], ["ingredients.id"], ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("food_id", "ingredient_id", name="uq_recipe_food_ingredient"),
    )
    op.create_index("ix_recipes_food_id", "recipes", ["food_id"], unique=False)
    op.create_index("ix_recipes_ingredient_id", "recipes", ["ingredient_id"], unique=False)

    # orders table
    op.create_table(
        "orders",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'placed'::character varying")),
        sa.Column("total_cents", sa.Integer(), nullable=False),
        sa.Column("subtotal_cents", sa.Integer(), nullable=False),
        sa.Column("tax_cents", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("delivery_fee_cents", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("pickup_delivery", sa.String(length=10), nullable=False),
        sa.Column("delivery_address", sa.String(length=500), nullable=True),
        sa.Column("delivery_distance_km", sa.Float(), nullable=True),
        sa.Column("portion_size", sa.String(length=10), nullable=False, server_default=sa.text("'regular'::character varying")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("total_cents >= subtotal_cents + tax_cents + delivery_fee_cents", name="check_total_covers_components"),
        sa.CheckConstraint("portion_size IN ('regular', 'large', 'family')", name="check_valid_portion_size"),
        sa.CheckConstraint("pickup_delivery IN ('pickup', 'delivery')", name="check_valid_delivery_type"),
        sa.CheckConstraint("status IN ('placed', 'confirmed', 'waiting', 'preparing', 'ready', 'out_for_delivery', 'delivered', 'picked_up', 'cancelled', 'rejected')", name="check_valid_status"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_orders_user_id", "orders", ["user_id"], unique=False)
    op.create_index("ix_orders_status", "orders", ["status"], unique=False)
    op.create_index("ix_orders_created_at", "orders", ["created_at"], unique=False)
    op.create_index("ix_orders_user_status", "orders", ["user_id", "status"], unique=False)

    # order_items table
    op.create_table(
        "order_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("food_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("portion_size", sa.String(length=10), nullable=False, server_default=sa.text("'regular'::character varying")),
        sa.Column("customization_ids", sa.JSON(), nullable=False, server_default=sa.text("'[]'")),
        sa.Column("price_cents", sa.Integer(), nullable=False),
        sa.Column("subtotal_cents", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("quantity > 0", name="check_positive_quantity"),
        sa.CheckConstraint("subtotal_cents = quantity * price_cents", name="check_subtotal_equals_quantity_times_price"),
        sa.ForeignKeyConstraint(["food_id"], ["foods.id"], ),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_order_items_order_id", "order_items", ["order_id"], unique=False)
    op.create_index("ix_order_items_food_id", "order_items", ["food_id"], unique=False)

    # payments table
    op.create_table(
        "payments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("order_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("method", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=15), nullable=False, server_default=sa.text("'pending'::character varying")),
        sa.Column("amount_cents", sa.Integer(), nullable=False),
        sa.Column("verified_by", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("amount_cents > 0", name="check_positive_amount"),
        sa.CheckConstraint("method IN ('advance_deposit', 'cod', 'pickup')", name="check_valid_payment_method"),
        sa.CheckConstraint("status IN ('pending', 'verified', 'paid')", name="check_valid_payment_status"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"], ),
        sa.ForeignKeyConstraint(["verified_by"], ["users.id"], ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_id", name="uq_payments_order_id"),
    )
    op.create_index("ix_payments_order_id", "payments", ["order_id"], unique=False)
    op.create_index("ix_payments_status", "payments", ["status"], unique=False)

    # delivery_zones table
    op.create_table(
        "delivery_zones",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.Column("max_distance_km", sa.Float(), nullable=False),
        sa.Column("rate_per_km", sa.Integer(), nullable=False),
        sa.Column("min_fee_cents", sa.Integer(), nullable=False, server_default=sa.text("0")),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("max_distance_km > 0", name="check_positive_max_distance"),
        sa.CheckConstraint("rate_per_km > 0", name="check_positive_rate_per_km"),
        sa.CheckConstraint("min_fee_cents >= 0", name="check_non_negative_min_fee"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_delivery_zones_name"),
    )
    op.create_index("ix_delivery_zones_name", "delivery_zones", ["name"], unique=False)
    op.create_index("ix_delivery_zones_max_distance", "delivery_zones", ["max_distance_km"], unique=False)

    # support_tickets table
    op.create_table(
        "support_tickets",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("subject", sa.String(length=100), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False, server_default=sa.text("'open'::character varying")),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("admin_reply", sa.Text(), nullable=True),
        sa.Column("resolved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.CheckConstraint("status IN ('open', 'in_progress', 'resolved', 'closed')", name="check_valid_ticket_status"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_support_tickets_user_id", "support_tickets", ["user_id"], unique=False)
    op.create_index("ix_support_tickets_status", "support_tickets", ["status"], unique=False)

    # audit_logs table
    op.create_table(
        "audit_logs",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("action", sa.String(length=50), nullable=False),
        sa.Column("target_table", sa.String(length=50), nullable=False),
        sa.Column("target_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("details", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_audit_logs_created_at", "audit_logs", ["created_at"], unique=False)
    op.create_index("ix_audit_logs_user_table", "audit_logs", ["user_id", "target_table"], unique=False)


def downgrade() -> None:
    """Downgrade schema - drop all tables in reverse order."""
    op.drop_index("ix_audit_logs_user_table", table_name="audit_logs")
    op.drop_index("ix_audit_logs_created_at", table_name="audit_logs")
    op.drop_table("audit_logs")

    op.drop_index("ix_support_tickets_status", table_name="support_tickets")
    op.drop_index("ix_support_tickets_user_id", table_name="support_tickets")
    op.drop_table("support_tickets")

    op.drop_index("ix_delivery_zones_max_distance", table_name="delivery_zones")
    op.drop_index("ix_delivery_zones_name", table_name="delivery_zones")
    op.drop_table("delivery_zones")

    op.drop_index("ix_payments_status", table_name="payments")
    op.drop_index("ix_payments_order_id", table_name="payments")
    op.drop_table("payments")

    op.drop_index("ix_order_items_food_id", table_name="order_items")
    op.drop_index("ix_order_items_order_id", table_name="order_items")
    op.drop_table("order_items")

    op.drop_index("ix_orders_user_status", table_name="orders")
    op.drop_index("ix_orders_created_at", table_name="orders")
    op.drop_index("ix_orders_status", table_name="orders")
    op.drop_index("ix_orders_user_id", table_name="orders")
    op.drop_table("orders")

    op.drop_index("ix_recipes_ingredient_id", table_name="recipes")
    op.drop_index("ix_recipes_food_id", table_name="recipes")
    op.drop_table("recipes")

    op.drop_index("ix_ingredients_minimum_stock", table_name="ingredients")
    op.drop_index("ix_ingredients_current_stock", table_name="ingredients")
    op.drop_index("ix_ingredients_name", table_name="ingredients")
    op.drop_table("ingredients")

    op.drop_index("ix_customizations_food_id", table_name="customizations")
    op.drop_table("customizations")

    op.drop_index("ix_foods_name", table_name="foods")
    op.drop_index("ix_foods_is_available", table_name="foods")
    op.drop_index("ix_foods_category_id", table_name="foods")
    op.drop_table("foods")

    op.drop_index("ix_categories_name", table_name="categories")
    op.drop_table("categories")

    op.drop_index("ix_users_role_active", table_name="users")
    op.drop_index("ix_users_email", table_name="users")
    op.drop_index("ix_users_username", table_name="users")
    op.drop_table("users")
