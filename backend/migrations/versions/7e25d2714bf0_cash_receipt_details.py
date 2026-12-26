"""Store the cash receipt timestamp, staff actor and reconciliation outcome."""

from alembic import op
import sqlalchemy as sa


revision = "7e25d2714bf0"
down_revision = "c7f32d6a8d47"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("payments", sa.Column("receipt_recorded_by", sa.Uuid(), nullable=True))
    op.add_column("payments", sa.Column("received_at", sa.DateTime(timezone=True), nullable=True))
    op.add_column("payments", sa.Column("receipt_status", sa.String(12), nullable=True))
    op.create_foreign_key("fk_payments_receipt_recorded_by", "payments", "users", ["receipt_recorded_by"], ["id"])
    op.create_check_constraint(
        "ck_payments_receipt_details", "payments",
        "(receipt_status IS NULL AND received_at IS NULL AND receipt_recorded_by IS NULL) OR "
        "(receipt_status IS NOT NULL AND receipt_status IN ('recorded', 'reconciled') AND "
        "received_at IS NOT NULL AND receipt_recorded_by IS NOT NULL AND status IN ('verified', 'paid'))",
    )


def downgrade():
    op.drop_constraint("ck_payments_receipt_details", "payments", type_="check")
    op.drop_constraint("fk_payments_receipt_recorded_by", "payments", type_="foreignkey")
    op.drop_column("payments", "receipt_status")
    op.drop_column("payments", "received_at")
    op.drop_column("payments", "receipt_recorded_by")
