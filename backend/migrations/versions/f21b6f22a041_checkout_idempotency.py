"""Record customer-scoped checkout idempotency keys."""

from alembic import op
import sqlalchemy as sa


revision = "f21b6f22a041"
down_revision = "ab891fe123c1"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("orders") as batch:
        batch.add_column(sa.Column("checkout_key", sa.Uuid(), nullable=True))
        batch.add_column(sa.Column("checkout_fingerprint", sa.String(64), nullable=True))
        batch.create_unique_constraint("uq_orders_user_checkout_key", ["user_id", "checkout_key"])


def downgrade():
    with op.batch_alter_table("orders") as batch:
        batch.drop_constraint("uq_orders_user_checkout_key", type_="unique")
        batch.drop_column("checkout_fingerprint")
        batch.drop_column("checkout_key")
