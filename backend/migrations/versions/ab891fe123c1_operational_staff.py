"""Add the operational staff role and persisted order assignments."""

from alembic import op
import sqlalchemy as sa


revision = "ab891fe123c1"
down_revision = "7e25d2714bf0"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("check_valid_role", type_="check")
        batch.create_check_constraint("check_valid_role", "role IN ('customer', 'admin', 'kitchen_staff', 'staff')")
    op.create_table(
        "operational_tasks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("order_id", sa.Uuid(), sa.ForeignKey("orders.id"), nullable=False),
        sa.Column("assignee_id", sa.Uuid(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("order_id", "kind", name="uq_operational_task_order_kind"),
        sa.CheckConstraint("kind IN ('pickup_handoff', 'dispatch', 'delivery_confirmation')", name="check_task_kind"),
        sa.CheckConstraint("status IN ('assigned', 'in_progress', 'completed')", name="check_task_status"),
    )
    op.create_index("ix_operational_tasks_assignee_id", "operational_tasks", ["assignee_id"])


def downgrade():
    if op.get_bind().execute(sa.text("SELECT 1 FROM users WHERE role = 'staff' LIMIT 1")).first():
        raise RuntimeError("Reassign or remove operational staff accounts before downgrading")
    op.drop_table("operational_tasks")
    with op.batch_alter_table("users") as batch:
        batch.drop_constraint("check_valid_role", type_="check")
        batch.create_check_constraint("check_valid_role", "role IN ('customer', 'admin', 'kitchen_staff')")
