"""An administrator's assignment for an order at the service counter."""

from uuid import UUID

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from dhaba.backend.core.database import Base
from dhaba.backend.models.base import TimestampMixin, UUIDMixin
from dhaba.backend.models.order import Order


TASK_ORDER_STATES = {
    "pickup_handoff": "ready",
    "dispatch": "ready",
    "delivery_confirmation": "out_for_delivery",
}


class OperationalTask(TimestampMixin, UUIDMixin, Base):
    __tablename__ = "operational_tasks"
    __table_args__ = (
        UniqueConstraint("order_id", "kind", name="uq_operational_task_order_kind"),
        CheckConstraint("kind IN ('pickup_handoff', 'dispatch', 'delivery_confirmation')", name="check_task_kind"),
        CheckConstraint("status IN ('assigned', 'in_progress', 'completed')", name="check_task_status"),
    )

    order_id: Mapped[UUID] = mapped_column(ForeignKey("orders.id"), nullable=False)
    assignee_id: Mapped[UUID] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    kind: Mapped[str] = mapped_column(String(24), nullable=False)
    status: Mapped[str] = mapped_column(String(16), default="assigned", nullable=False)
    order: Mapped[Order] = relationship(lazy="selectin")

    @property
    def actionable(self) -> bool:
        return self.status != "completed" and self.order.status == TASK_ORDER_STATES[self.kind]
