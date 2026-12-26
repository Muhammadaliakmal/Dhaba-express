"""Record whether an order's inventory was restored on cancellation."""

from alembic import op
import sqlalchemy as sa


revision = "c7f32d6a8d47"
down_revision = "b74df2c991b3"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("orders", sa.Column("ingredients_restored", sa.Boolean(), nullable=True))


def downgrade():
    op.drop_column("orders", "ingredients_restored")
