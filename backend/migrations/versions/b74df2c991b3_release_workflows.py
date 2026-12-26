"""Add verified reviews, in-app notifications and catalog history."""

from alembic import op
import sqlalchemy as sa


revision = "b74df2c991b3"
down_revision = "af4727c815f2"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "reviews",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("order_id", sa.Uuid(), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("customer_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("rating", sa.Integer(), nullable=False),
        sa.Column("comment", sa.Text(), nullable=False),
        sa.Column("status", sa.String(10), nullable=False, server_default="visible"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("order_id", name="uq_review_order"),
        sa.CheckConstraint("rating BETWEEN 1 AND 5", name="ck_review_rating"),
        sa.CheckConstraint("status IN ('visible', 'hidden', 'removed')", name="ck_review_status"),
    )
    op.create_index("ix_reviews_customer_id", "reviews", ["customer_id"])
    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("user_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("title", sa.String(120), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("order_id", sa.Uuid(), sa.ForeignKey("orders.id"), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_notifications_user_created", "notifications", ["user_id", "created_at"])
    op.add_column("customizations", sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column("users", sa.Column("can_verify_cash", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column("order_items", sa.Column("food_name_snapshot", sa.String(100), nullable=True))
    op.add_column("order_items", sa.Column("customization_names", sa.JSON(), nullable=True))
    op.add_column("order_items", sa.Column("ingredients_per_unit", sa.JSON(), nullable=True))
    op.create_index("ix_foods_category_available", "foods", ["category_id", "is_available"])
    op.create_index(
        "ix_ingredients_low_stock", "ingredients", ["id"],
        postgresql_where=sa.text("is_active AND current_stock <= minimum_stock"),
    )
    op.create_check_constraint("ck_ingredient_stock", "ingredients", "current_stock >= 0 AND minimum_stock >= 0")


def downgrade():
    op.drop_constraint("ck_ingredient_stock", "ingredients", type_="check")
    op.drop_index("ix_ingredients_low_stock", table_name="ingredients")
    op.drop_index("ix_foods_category_available", table_name="foods")
    op.drop_column("order_items", "customization_names")
    op.drop_column("order_items", "ingredients_per_unit")
    op.drop_column("order_items", "food_name_snapshot")
    op.drop_column("users", "can_verify_cash")
    op.drop_column("customizations", "is_active")
    op.drop_table("notifications")
    op.drop_table("reviews")
