"""Permit the documented cooked order state."""

from alembic import op
import sqlalchemy as sa

revision = "af4727c815f2"
down_revision = "8950ec194a26"
branch_labels = None
depends_on = None

_BASE = "'placed', 'confirmed', 'waiting', 'preparing', 'ready', 'out_for_delivery', 'delivered', 'picked_up', 'cancelled', 'rejected'"


def upgrade():
    op.drop_constraint("check_valid_status", "orders", type_="check")
    op.create_check_constraint("check_valid_status", "orders", f"status IN ({_BASE}, 'cooked')")
    op.add_column("orders", sa.Column("ingredient_reservation", sa.JSON(), nullable=True))
    op.add_column("orders", sa.Column("tax_basis_points", sa.Integer(), nullable=True))
    tax = op.create_table(
        "tax_configuration",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=False),
        sa.Column("basis_points", sa.Integer(), nullable=False),
        sa.CheckConstraint("id = 1", name="check_tax_singleton"),
        sa.CheckConstraint("basis_points BETWEEN 0 AND 10000", name="check_tax_basis_points"),
    )
    op.bulk_insert(tax, [{"id": 1, "basis_points": 500}])


def downgrade():
    op.drop_table("tax_configuration")
    op.drop_column("orders", "tax_basis_points")
    op.drop_column("orders", "ingredient_reservation")
    # Cooked orders have finished occupying a stove and can be dispatched as ready.
    op.execute("UPDATE orders SET status = 'ready' WHERE status = 'cooked'")
    op.drop_constraint("check_valid_status", "orders", type_="check")
    op.create_check_constraint("check_valid_status", "orders", f"status IN ({_BASE})")
